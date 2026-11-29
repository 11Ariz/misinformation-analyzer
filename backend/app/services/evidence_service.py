"""
Real-time external evidence retrieval service.
Queries web search (ddgs), Google News RSS, Bing News RSS, OpenAlex (with full abstracts),
and PubMed (with full abstracts via efetch) concurrently to gather real-world evidence.
"""
import re
import time
import logging
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Any
from urllib.parse import quote_plus, urlparse
import httpx
import feedparser
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

FACT_CHECK_DOMAINS = {
    "snopes.com", "politifact.com", "factcheck.org", "fullfact.org",
    "leadstories.com", "altnews.in", "boomlive.in", "factly.in",
    "vishvasnews.com", "newschecker.in", "thip.media", "sciencefeedback.co",
    "healthfeedback.org", "climatefeedback.org", "factcheck.afp.com",
    "checkyourfact.com", "aap.com.au", "logicallyfacts.com",
}

SCIENTIFIC_DOMAINS = {
    "who.int", "cdc.gov", "nih.gov", "pubmed.ncbi.nlm.nih.gov", "ncbi.nlm.nih.gov",
    "nasa.gov", "noaa.gov", "nature.com", "science.org", "thelancet.com",
    "nejm.org", "bmj.com", "jamanetwork.com", "openalex.org", "doi.org",
    "mayoclinic.org", "clevelandclinic.org", "hopkinsmedicine.org", "drugs.com",
    "medlineplus.gov", "en.wikipedia.org", "wikipedia.org", "britannica.com",
    "science.nasa.gov", "usgs.gov", "nhs.uk",
}

ESTABLISHED_NEWS_DOMAINS = {
    "reuters.com", "apnews.com", "bbc.com", "bbc.co.uk", "npr.org",
    "pbs.org", "theguardian.com", "nytimes.com", "washingtonpost.com",
    "thehindu.com", "indianexpress.com", "pib.gov.in", "ptinews.com",
}

SCIENTIFIC_KEYWORDS = {
    "vaccine", "vaccines", "covid", "covid-19", "virus", "viruses", "bacterial", "bacteria",
    "antibiotic", "antibiotics", "cancer", "cure", "curative", "disease", "diseases", "bleach",
    "medicine", "drug", "clinical", "study", "climate", "warming", "earth",
    "sun", "moon", "planet", "orbit", "nasa", "dna", "mrna", "health", "heart",
    "cardiovascular", "physical", "activity", "exercise", "blood", "pressure",
    "doctor", "medical", "autism", "5g", "radiation", "water", "fluoride",
    "diabetes", "gravity", "boils", "temperature", "cell", "infection", "prevents",
}


def _classify_domain(url: str, publisher: str = "") -> str:
    host = (urlparse(url).hostname or "").lower().removeprefix("www.")
    if any(host == d or host.endswith("." + d) for d in FACT_CHECK_DOMAINS) or "fact check" in publisher.lower() or "factcheck" in host:
        return "fact_checker"
    if any(host == d or host.endswith("." + d) for d in SCIENTIFIC_DOMAINS) or host.endswith(".gov") or host.endswith(".edu"):
        return "scientific_authority"
    if any(host == d or host.endswith("." + d) for d in ESTABLISHED_NEWS_DOMAINS):
        return "established_news"
    return "web"


def extract_core_claim(claim_text: str) -> str:
    """Extract the primary headline/claim sentence, stripping meta-labels like 'Headline:' or 'Content:'."""
    clean = re.sub(r"https?://\S+", "", claim_text).strip()
    # Split off "\n\nContent:" section if user pasted Headline + Content
    first_block = re.split(r"\n+\s*(?:content|body|details|source)\s*:\s*", clean, maxsplit=1, flags=re.IGNORECASE)[0].strip()
    first_block = re.sub(
        r"^(?:headline|claim|breaking\s+hoax|breaking\s+news|breaking|unconfirmed\s+rumor|rumor|fake\s+news)\s*:\s*",
        "",
        first_block,
        flags=re.IGNORECASE,
    ).strip()
    # Take first sentence if multiple sentences
    first_sent = re.split(r"(?<=[.!?])\s+", first_block)[0].strip()
    return first_sent or first_block or clean


def _build_search_query(claim_text: str) -> str:
    core = extract_core_claim(claim_text)
    clean = re.sub(r"[^\w\s\-']", " ", core)
    stopwords = {
        "the", "a", "an", "and", "or", "is", "are", "was", "were", "be", "been",
        "in", "on", "at", "to", "for", "of", "with", "by", "from", "that", "this",
        "it", "as", "into", "about", "than", "then", "also", "very", "just",
        "every", "completely", "totally", "actually", "claim", "claims", "viral",
        "online", "breaking", "hoax", "rumor", "unconfirmed", "headline", "content",
        "minutes", "hours", "days",
    }
    words = [w for w in clean.split() if len(w) > 1 and w.lower() not in stopwords]
    return " ".join(words[:7]) if words else " ".join(clean.split()[:7])


def _clean_html_text(raw: str) -> str:
    if not raw or ("<" not in raw and ">" not in raw):
        return raw.strip()
    return BeautifulSoup(raw, "html.parser").get_text(" ", strip=True)


def _search_google_news(query: str, max_items: int = 5) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    try:
        url = f"https://news.google.com/rss/search?q={quote_plus(query)}&hl=en-US&gl=US&ceid=US:en"
        resp = httpx.get(url, timeout=8.0, headers={"User-Agent": "Mozilla/5.0"})
        if resp.status_code != 200:
            return results
        feed = feedparser.parse(resp.text)
        for entry in feed.entries[:max_items]:
            raw_title = getattr(entry, "title", "") or ""
            source_obj = getattr(entry, "source", None)
            publisher = getattr(source_obj, "title", "") if source_obj else ""
            link = getattr(entry, "link", "") or ""
            published = getattr(entry, "published", "") or ""
            snippet = _clean_html_text(getattr(entry, "summary", "") or "")
            title = raw_title
            if publisher and title.endswith(f" - {publisher}"):
                title = title[: -len(f" - {publisher}")]
            source_url = getattr(source_obj, "href", "") if source_obj else ""
            domain_url = source_url or link
            results.append({
                "title": title.strip(),
                "snippet": snippet[:450] if snippet else title.strip(),
                "url": link,
                "source_name": publisher or (urlparse(domain_url).hostname or "News"),
                "domain": (urlparse(domain_url).hostname or "").lower().removeprefix("www."),
                "source_tier": _classify_domain(domain_url, publisher),
                "published_at": published,
                "provider": "google_news",
            })
    except Exception as e:
        logger.warning(f"Google News RSS search failed: {e}")
    return results


def _search_bing_news(query: str, max_items: int = 4) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    try:
        url = f"https://www.bing.com/news/search?q={quote_plus(query)}&format=rss"
        resp = httpx.get(url, timeout=8.0, headers={"User-Agent": "Mozilla/5.0"})
        if resp.status_code != 200:
            return results
        feed = feedparser.parse(resp.text)
        for entry in feed.entries[:max_items]:
            title = (getattr(entry, "title", "") or "").strip()
            link = getattr(entry, "link", "") or ""
            desc = _clean_html_text(getattr(entry, "description", "") or "")
            host = (urlparse(link).hostname or "bing-news").lower().removeprefix("www.")
            results.append({
                "title": title,
                "snippet": desc[:450] if desc else title,
                "url": link,
                "source_name": host,
                "domain": host,
                "source_tier": _classify_domain(link, title),
                "published_at": getattr(entry, "published", "") or "",
                "provider": "bing_news",
            })
    except Exception as e:
        logger.warning(f"Bing News RSS failed: {e}")
    return results


def _search_web_ddg(query: str, max_items: int = 6, prefer_encyclopedic: bool = False) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    try:
        from ddgs import DDGS
        items = []
        short_q = " ".join(query.split()[:4])
        candidates = [("yahoo", short_q), ("auto", query)] if prefer_encyclopedic else [("auto", query), ("yahoo", short_q)]
        for attempt, (backend, q) in enumerate(candidates):
            if not q:
                continue
            try:
                items = list(DDGS(timeout=6).text(q, backend=backend, max_results=max_items))
                if items:
                    break
            except Exception:
                if attempt < len(candidates) - 1:
                    time.sleep(0.25)
        for item in items:
            href = item.get("href") or ""
            results.append({
                "title": (item.get("title") or "").strip(),
                "snippet": (item.get("body") or "").strip()[:500],
                "url": href,
                "source_name": (urlparse(href).hostname or "Web").removeprefix("www."),
                "domain": (urlparse(href).hostname or "").lower().removeprefix("www."),
                "source_tier": _classify_domain(href, item.get("title") or ""),
                "published_at": "",
                "provider": "web_search",
            })
    except Exception as e:
        logger.warning(f"Web search failed: {e}")
    return results


def _search_pubmed(query: str, max_items: int = 3) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    try:
        esearch = httpx.get(
            "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",
            params={"db": "pubmed", "term": query, "retmode": "json", "retmax": max_items, "sort": "relevance"},
            timeout=6.0,
        )
        if esearch.status_code != 200:
            return results
        ids = esearch.json().get("esearchresult", {}).get("idlist", [])
        if not ids:
            return results
        efetch = httpx.get(
            "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi",
            params={"db": "pubmed", "id": ",".join(ids), "retmode": "xml"},
            timeout=7.0,
        )
        if efetch.status_code != 200:
            return results
        root = ET.fromstring(efetch.text)
        for article in root.findall(".//PubmedArticle"):
            pmid = article.findtext(".//MedlineCitation/PMID") or ""
            title = "".join(article.find(".//ArticleTitle").itertext()).strip() if article.find(".//ArticleTitle") is not None else ""
            if len(title.split()) < 4:
                continue
            journal = article.findtext(".//Journal/Title") or "PubMed"
            year = article.findtext(".//JournalIssue/PubDate/Year") or ""
            abs_parts = ["".join(el.itertext()).strip() for el in article.findall(".//AbstractText")]
            abstract = " ".join(abs_parts).strip()
            snippet = abstract[:500] if abstract else f"Peer-reviewed paper in {journal} ({year}): {title}"
            results.append({
                "title": title,
                "snippet": snippet,
                "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                "source_name": journal,
                "domain": "pubmed.ncbi.nlm.nih.gov",
                "source_tier": "scientific_authority",
                "published_at": year,
                "provider": "pubmed",
            })
    except Exception as e:
        logger.warning(f"PubMed search failed: {e}")
    return results


def _reconstruct_openalex_abstract(inv_idx: dict) -> str:
    if not inv_idx or not isinstance(inv_idx, dict):
        return ""
    pos_word: List[tuple] = []
    for word, positions in inv_idx.items():
        if isinstance(positions, list):
            for p in positions:
                pos_word.append((p, word))
    pos_word.sort(key=lambda x: x[0])
    return " ".join(w for _, w in pos_word)


def _search_openalex(query: str, max_items: int = 3) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    try:
        resp = httpx.get(
            "https://api.openalex.org/works",
            params={
                "search": query,
                "filter": "has_abstract:true",
                "per-page": max_items,
                "select": "id,title,publication_year,doi,primary_location,abstract_inverted_index",
            },
            timeout=6.0,
            headers={"User-Agent": "MisInfoAnalyzer/1.0 (mailto:research@example.com)"},
        )
        if resp.status_code != 200:
            return results
        for w in resp.json().get("results", []):
            title = (w.get("title") or "").strip()
            if not title or len(title.split()) < 4:
                continue
            doi = w.get("doi") or w.get("id") or ""
            year = w.get("publication_year") or ""
            loc = (w.get("primary_location") or {}).get("source") or {}
            venue = loc.get("display_name") or "Academic Literature"
            abstract = _reconstruct_openalex_abstract(w.get("abstract_inverted_index") or {})
            snippet = abstract[:500] if abstract else f"Academic study in {venue} ({year}): {title}"
            results.append({
                "title": title,
                "snippet": snippet,
                "url": doi,
                "source_name": venue,
                "domain": "openalex.org",
                "source_tier": "scientific_authority",
                "published_at": str(year),
                "provider": "openalex",
            })
    except Exception as e:
        logger.warning(f"OpenAlex search failed: {e}")
    return results


def retrieve_live_evidence(claim_text: str, max_total: int = 12) -> List[Dict[str, Any]]:
    """
    Search external web, news, fact-check, and scientific sources in parallel
    and return deduplicated evidence records.
    """
    query = _build_search_query(claim_text)
    if not query:
        return []

    query_lower = query.lower()
    is_scientific = any(k in query_lower for k in SCIENTIFIC_KEYWORDS)

    tasks = {
        "web_general": (lambda: _search_web_ddg(query, max_items=6, prefer_encyclopedic=is_scientific)),
        "gnews_general": (lambda: _search_google_news(query, 4)),
        "gnews_factcheck": (lambda: _search_google_news(f"{query} fact check", 3)),
        "bing_news": (lambda: _search_bing_news(query, 3)),
    }
    if is_scientific:
        tasks["pubmed"] = (lambda: _search_pubmed(query, 3))
        tasks["openalex"] = (lambda: _search_openalex(query, 3))

    raw_items: List[Dict[str, Any]] = []
    pool = ThreadPoolExecutor(max_workers=6)
    try:
        futures = [pool.submit(fn) for fn in tasks.values()]
        try:
            for fut in as_completed(futures, timeout=14):
                try:
                    raw_items.extend(fut.result())
                except Exception:
                    pass
        except TimeoutError:
            logger.warning("Some evidence providers timed out; continuing with partial results")
    finally:
        pool.shutdown(wait=False, cancel_futures=True)

    seen_keys = set()
    deduped: List[Dict[str, Any]] = []
    tier_order = {"fact_checker": 0, "scientific_authority": 1, "established_news": 2, "web": 3}
    raw_items.sort(key=lambda x: tier_order.get(x.get("source_tier", "web"), 3))

    for item in raw_items:
        title_key = re.sub(r"\W+", "", item.get("title", "").lower())[:60]
        if not title_key or title_key in seen_keys:
            continue
        seen_keys.add(title_key)
        deduped.append(item)
        if len(deduped) >= max_total:
            break

    return deduped

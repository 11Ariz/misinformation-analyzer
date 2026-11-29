"""
SSRF-safe URL fetching, clean article extraction, and document parsing
(PDF, DOCX, CSV, TXT) per SRS FR-03, FR-04, 7.11, and 7.12.
"""
import io
import csv
import os
from typing import Dict, Any, Optional
from urllib.parse import urljoin, urlparse
import httpx
from bs4 import BeautifulSoup

try:
    import trafilatura
except ImportError:
    trafilatura = None

from app.core.config import settings
from app.services.url_validator import validate_safe_url

MAX_REDIRECTS = 5
MAX_DOWNLOAD_BYTES = 2 * 1024 * 1024  # 2 MB HTML cap


def fetch_and_extract_url(url: str) -> Dict[str, Any]:
    """
    Fetch an external HTTP/HTTPS article URL safely (revalidating every redirect
    to prevent SSRF) and extract clean title, body text, domain, author, and date.
    """
    current_url = validate_safe_url(url)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    with httpx.Client(follow_redirects=False, timeout=12.0, headers=headers) as client:
        resp = None
        for _ in range(MAX_REDIRECTS + 1):
            resp = client.get(current_url)
            if resp.status_code in (301, 302, 303, 307, 308):
                loc = resp.headers.get("location")
                if not loc:
                    break
                next_url = urljoin(current_url, loc)
                current_url = validate_safe_url(next_url)
                continue
            break

        if resp is None:
            raise ValueError("No response from target URL")
        if resp.status_code >= 400:
            raise ValueError(f"Target URL returned HTTP {resp.status_code}")

        content_type = resp.headers.get("content-type", "").lower()
        if "text/html" not in content_type and "text/plain" not in content_type and "application/xhtml" not in content_type:
            raise ValueError(f"Unsupported content type: {content_type}")

        raw_bytes = resp.content[:MAX_DOWNLOAD_BYTES]
        html = raw_bytes.decode(resp.encoding or "utf-8", errors="replace")

    parsed = urlparse(current_url)
    domain = (parsed.hostname or "").lower().removeprefix("www.")

    title = ""
    author = ""
    published_at = ""
    extracted_text = ""

    if trafilatura is not None:
        try:
            meta = trafilatura.extract_metadata(html)
            if meta:
                title = meta.title or ""
                author = meta.author or ""
                published_at = meta.date or ""
            extracted_text = trafilatura.extract(
                html,
                include_comments=False,
                include_tables=False,
                favor_precision=True,
            ) or ""
        except Exception:
            pass

    soup = BeautifulSoup(html, "html.parser")
    if not title:
        og_title = soup.find("meta", property="og:title")
        if og_title and og_title.get("content"):
            title = og_title["content"].strip()
        elif soup.title and soup.title.string:
            title = soup.title.string.strip()

    if not extracted_text:
        for tag in soup(["script", "style", "noscript", "nav", "footer", "header"]):
            tag.decompose()
        paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all(["p", "article", "h1", "h2"])]
        extracted_text = "\n".join(p for p in paragraphs if len(p) > 30)

    if not extracted_text and title:
        extracted_text = title

    return {
        "final_url": current_url,
        "domain": domain,
        "title": title[:500],
        "author": author[:200],
        "published_at": published_at[:50],
        "text": extracted_text[:15000],
    }


def extract_text_from_upload(filename: str, content: bytes) -> str:
    """
    Safely extract text from uploaded PDF, DOCX, CSV, or TXT files (SRS 7.11).
    """
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise ValueError(f"File exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB} MB")

    safe_name = os.path.basename(filename or "")
    _, ext = os.path.splitext(safe_name.lower())
    if ext not in settings.ALLOWED_UPLOAD_EXTENSIONS:
        raise ValueError(f"Unsupported file extension '{ext}'. Allowed: {settings.ALLOWED_UPLOAD_EXTENSIONS}")

    if ext == ".txt":
        return content.decode("utf-8", errors="replace").strip()[:20000]

    if ext == ".csv":
        text_data = content.decode("utf-8", errors="replace")
        reader = csv.reader(io.StringIO(text_data))
        rows = [" | ".join(row) for _, row in zip(range(200), reader) if any(cell.strip() for cell in row)]
        return "\n".join(rows)[:20000]

    if ext == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(content))
        pages = [page.extract_text() or "" for page in reader.pages[:25]]
        extracted = "\n".join(pages).strip()
        if not extracted:
            raise ValueError("Could not extract readable text from PDF")
        return extracted[:20000]

    if ext == ".docx":
        import docx
        document = docx.Document(io.BytesIO(content))
        paras = [p.text.strip() for p in document.paragraphs if p.text.strip()]
        extracted = "\n".join(paras).strip()
        if not extracted:
            raise ValueError("Could not extract readable text from DOCX")
        return extracted[:20000]

    raise ValueError("Unsupported file type")

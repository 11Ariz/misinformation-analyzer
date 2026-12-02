"""
Real-world 3-class Natural Language Inference (NLI) claim-evidence verifier.
Supports 3 backends automatically:
1. Local Transformer NLI: cross-encoder/nli-deberta-v3-small (when PyTorch is installed)
2. Cloud API NLI: Gemini or Groq API (0 MB local RAM, when GEMINI_API_KEY or GROQ_API_KEY is set)
3. Lightweight Polarity + Lexical Overlap NLI (for 512MB free-tier cloud without PyTorch/keys)
"""
import os
import re
import json
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

_tokenizer = None
_model = None
_nli_unavailable = False

NLI_MODEL_NAME = "cross-encoder/nli-deberta-v3-small"

DEBUNK_PATTERNS = re.compile(
    r"\b(fact[\s\-]?check\s*:\s*false|rated\s+false|pants\s+on\s+fire|"
    r"false\s+claim|debunked|hoax|death\s+hoax|fake\s+death|fabricated|baseless|no\s+evidence\s+(that|to\s+support)|"
    r"does\s+not\s+(cure|cause|prevent|work|spread|kill)|do\s+not\s+(cure|cause|prevent|work|spread|kill)|"
    r"cannot\s+(cure|cause|prevent|spread|kill)|won't\s+(cure|prevent|kill)|is\s+(a\s+)?myth|not\s+true\s+that|"
    r"is\s+alive|still\s+alive|fake\s+news|misleading\s+claim|scientifically\s+unfounded|proven\s+false|"
    r"warns\s+against|do\s+not\s+drink)\b",
    re.IGNORECASE,
)

CONFIRM_PATTERNS = re.compile(
    r"\b(fact[\s\-]?check\s*:\s*true|rated\s+true|confirmed\s+by|"
    r"peer[\s\-]?reviewed\s+(study|research)\s+(confirms|shows|found)|"
    r"scientifically\s+proven|official\s+data\s+(shows|confirms))\b",
    re.IGNORECASE,
)

NEGATION_WORDS = re.compile(
    r"\b(not|no|never|ineffective|cannot|can't|don't|doesn't|won't|neither|unable|fails|false|fake|myth|hoax|debunked|denied)\b",
    re.IGNORECASE,
)

ALIVE_CLAIM_RE = re.compile(r"\b(is\s+alive|still\s+alive|alive\s+today|not\s+dead|living)\b", re.IGNORECASE)
DEATH_EVIDENCE_RE = re.compile(
    r"\b(died|dies|dead|has\s+died|passed\s+away|dead\s+at\s+\d+|dies\s+at\s+\d+|dies\s+aged\s+\d+)\b|"
    r"\b\d{4}\s*[–—-]\s*(?:january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2},\s*\d{4}\b",
    re.IGNORECASE,
)


def _has_alive_death_conflict(claim_text: str, evidence_text: str) -> bool:
    """Detect direct factual contradiction when a claim asserts someone is alive but evidence reports their death."""
    if not ALIVE_CLAIM_RE.search(claim_text):
        return False
    if re.search(r"\b(death\s+hoax|fake\s+death|not\s+dead|still\s+alive|rumor)\b", evidence_text, re.IGNORECASE):
        return False
    return bool(DEATH_EVIDENCE_RE.search(evidence_text))


def _load_nli():
    global _tokenizer, _model, _nli_unavailable
    if _nli_unavailable:
        return None, None
    if _model is not None and _tokenizer is not None:
        return _tokenizer, _model
    try:
        from transformers import AutoTokenizer, AutoModelForSequenceClassification
        logger.info(f"Loading 3-class NLI model: {NLI_MODEL_NAME}")
        _tokenizer = AutoTokenizer.from_pretrained(NLI_MODEL_NAME)
        _model = AutoModelForSequenceClassification.from_pretrained(NLI_MODEL_NAME)
        _model.eval()
        return _tokenizer, _model
    except Exception as e:
        logger.info(f"Local NLI model unavailable, using Cloud/Lite verifier: {e}")
        _nli_unavailable = True
        return None, None


_working_gemini_model: str | None = None
_working_groq_model: str | None = None

GEMINI_CANDIDATE_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
)
GROQ_CANDIDATE_MODELS = (
    "llama-3.3-70b-versatile",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
    "llama-3.1-8b-instant",
)


def _cloud_api_nli(premise: str, hypothesis: str) -> Dict[str, Any] | None:
    """Optional zero-RAM cloud NLI via Gemini or Groq free APIs if key is configured."""
    global _working_gemini_model, _working_groq_model
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    if not gemini_key and not groq_key:
        return None

    import httpx
    prompt = (
        f"Evaluate whether the Evidence entails, contradicts, or is neutral to the Claim.\n"
        f"Evidence: {premise[:900]}\n"
        f"Claim: {hypothesis[:350]}\n"
        f'Respond ONLY with JSON: {{"label": "entailment"|"contradiction"|"neutral", "confidence": 0.0-1.0}}'
    )
    try:
        if gemini_key:
            candidates = (
                (_working_gemini_model,) + tuple(m for m in GEMINI_CANDIDATE_MODELS if m != _working_gemini_model)
                if _working_gemini_model
                else GEMINI_CANDIDATE_MODELS
            )
            for model_id in candidates:
                try:
                    r = httpx.post(
                        f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={gemini_key}",
                        json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.0}},
                        timeout=8.0,
                    )
                    if r.status_code == 200:
                        txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                        m = re.search(r"\{.*\}", txt, re.DOTALL)
                        if m:
                            _working_gemini_model = model_id
                            data = json.loads(m.group(0))
                            lbl = data.get("label", "neutral")
                            conf = float(data.get("confidence", 0.7))
                            return {
                                "entailment": conf if lbl == "entailment" else 0.05,
                                "contradiction": conf if lbl == "contradiction" else 0.05,
                                "neutral": conf if lbl == "neutral" else 0.1,
                                "label": lbl,
                                "available": True,
                            }
                    else:
                        logger.warning("Gemini NLI (%s) returned %s", model_id, r.status_code)
                except Exception as exc:
                    logger.warning("Gemini NLI (%s) failed: %s", model_id, exc)
        if groq_key:
            candidates = (
                (_working_groq_model,) + tuple(m for m in GROQ_CANDIDATE_MODELS if m != _working_groq_model)
                if _working_groq_model
                else GROQ_CANDIDATE_MODELS
            )
            for model_id in candidates:
                try:
                    r = httpx.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers={"Authorization": f"Bearer {groq_key}"},
                        json={"model": model_id, "messages": [{"role": "user", "content": prompt}], "temperature": 0.0},
                        timeout=8.0,
                    )
                    if r.status_code == 200:
                        txt = r.json()["choices"][0]["message"]["content"]
                        m = re.search(r"\{.*\}", txt, re.DOTALL)
                        if m:
                            _working_groq_model = model_id
                            data = json.loads(m.group(0))
                            lbl = data.get("label", "neutral")
                            conf = float(data.get("confidence", 0.7))
                            return {
                                "entailment": conf if lbl == "entailment" else 0.05,
                                "contradiction": conf if lbl == "contradiction" else 0.05,
                                "neutral": conf if lbl == "neutral" else 0.1,
                                "label": lbl,
                                "available": True,
                            }
                    else:
                        logger.warning("Groq NLI (%s) returned %s", model_id, r.status_code)
                except Exception as exc:
                    logger.warning("Groq NLI (%s) failed: %s", model_id, exc)
    except Exception as exc:
        logger.warning("Cloud NLI error: %s", exc)
    return None


def _lexical_nli_fallback(premise: str, hypothesis: str, overlap: float, tier: str) -> Dict[str, Any]:
    """
    Lightweight zero-dependency stance fallback for serverless/512MB deployments without PyTorch.
    Combines proposition overlap, negation polarity alignment, and authoritative source cues.
    """
    claim_neg = bool(NEGATION_WORDS.search(hypothesis))
    prem_neg = bool(NEGATION_WORDS.search(premise))

    if DEBUNK_PATTERNS.search(premise) and not claim_neg:
        return {"entailment": 0.05, "neutral": 0.10, "contradiction": 0.85, "label": "contradiction", "available": True}
    if CONFIRM_PATTERNS.search(premise) and overlap >= 0.40:
        return {"entailment": 0.82, "neutral": 0.13, "contradiction": 0.05, "label": "entailment", "available": True}

    if tier in ("fact_checker", "scientific_authority", "established_news") and overlap >= 0.45:
        if not claim_neg and prem_neg:
            return {"entailment": 0.10, "neutral": 0.25, "contradiction": 0.65, "label": "contradiction", "available": True}
        if claim_neg == prem_neg:
            ent = 0.78 if overlap >= 0.65 else 0.68
            return {"entailment": ent, "neutral": round(1.0 - ent - 0.08, 2), "contradiction": 0.08, "label": "entailment", "available": True}

    if tier == "web" and overlap >= 0.60 and claim_neg == prem_neg:
        return {"entailment": 0.58, "neutral": 0.32, "contradiction": 0.10, "label": "entailment", "available": True}

    return {"entailment": 0.20, "neutral": 0.65, "contradiction": 0.15, "label": "neutral", "available": False}


def score_evidence_pair(premise: str, hypothesis: str, overlap: float = 0.0, tier: str = "web") -> Dict[str, Any]:
    tokenizer, model = _load_nli()
    if tokenizer is None or model is None:
        api_res = _cloud_api_nli(premise, hypothesis)
        if api_res is not None:
            return api_res
        return _lexical_nli_fallback(premise, hypothesis, overlap=overlap, tier=tier)

    import torch
    inputs = tokenizer(
        premise[:1200],
        hypothesis[:400],
        truncation=True,
        max_length=512,
        return_tensors="pt",
    )
    with torch.no_grad():
        outputs = model(**inputs)
        probs = torch.softmax(outputs.logits[0], dim=-1).tolist()

    id2label = getattr(model.config, "id2label", {0: "contradiction", 1: "entailment", 2: "neutral"})
    mapped = {"entailment": 0.0, "neutral": 0.0, "contradiction": 0.0}
    for idx, p in enumerate(probs):
        lbl = str(id2label.get(idx, "")).lower().strip()
        if lbl.startswith("not_entail") or "contra" in lbl:
            mapped["contradiction"] += p
        elif lbl.startswith("entail") or lbl == "entailment":
            mapped["entailment"] += p
        else:
            mapped["neutral"] += p

    best_label = max(mapped, key=lambda k: mapped[k])
    return {
        "entailment": round(mapped["entailment"], 4),
        "neutral": round(mapped["neutral"], 4),
        "contradiction": round(mapped["contradiction"], 4),
        "label": best_label,
        "available": True,
    }


_SYNONYM_GROUPS = {
    "died": "life_status", "dies": "life_status", "dead": "life_status", "death": "life_status",
    "passed": "life_status", "passing": "life_status", "obituary": "life_status",
    "alive": "life_status", "living": "life_status",
    "cured": "cure", "cures": "cure", "curing": "cure", "heals": "cure", "treats": "cure",
    "caused": "cause", "causes": "cause", "causing": "cause",
    "won": "win", "wins": "win", "winning": "win", "victory": "win",
    "elected": "elect", "elects": "elect", "election": "elect",
    "banned": "ban", "bans": "ban", "banning": "ban",
    "launched": "launch", "launches": "launch", "launching": "launch",
    "confirmed": "confirm", "confirms": "confirm",
    "orbits": "orbit", "orbited": "orbit", "orbiting": "orbit",
}


def _normalize_token(w: str) -> str:
    w = _SYNONYM_GROUPS.get(w, w)
    if len(w) >= 6:
        for suf in ("ing", "ed", "es", "ly", "s"):
            if w.endswith(suf) and len(w) - len(suf) >= 4:
                return w[: -len(suf)]
    return w


def _content_word_overlap(claim_text: str, evidence_text: str) -> float:
    stops = {"the", "a", "an", "in", "on", "at", "to", "for", "of", "and", "or", "is", "are", "was", "were", "my", "his", "her"}
    c_words = {_normalize_token(w) for w in re.findall(r"\b[a-zA-Z0-9]{3,}\b", claim_text.lower()) if w not in stops}
    e_words = {_normalize_token(w) for w in re.findall(r"\b[a-zA-Z0-9]{3,}\b", evidence_text.lower()) if w not in stops}
    if not c_words:
        return 0.0
    return len(c_words & e_words) / len(c_words)


def evaluate_claim_against_evidence(claim_text: str, evidence_items: List[Dict[str, Any]]) -> Dict[str, Any]:
    tier_weights = {
        "fact_checker": 1.6,
        "scientific_authority": 1.45,
        "established_news": 1.15,
        "web": 0.75,
    }

    support_score = 0.0
    contradict_score = 0.0
    relevant_count = 0
    fact_check_false_hits = 0
    fact_check_true_hits = 0
    scored_evidence: List[Dict[str, Any]] = []

    claim_has_negation = bool(
        re.search(r"\b(not|no|never|ineffective|cannot|can't|don't|doesn't|won't|neither|unable|fails)\b", claim_text, re.IGNORECASE)
    )

    for item in evidence_items:
        relevance = float(item.get("relevance_score", 0.5))
        tier = item.get("source_tier", "web")
        title = item.get("title", "")
        snippet = item.get("snippet", "")
        combined = f"{title}. {snippet}".strip()
        overlap = _content_word_overlap(claim_text, combined)

        if tier == "web":
            if relevance < 0.45 or overlap < 0.45:
                continue
        else:
            if relevance < 0.30 or overlap < 0.20:
                continue

        relevant_count += 1
        weight = tier_weights.get(tier, 0.75) * (relevance ** 1.3 + 0.3)

        nli = score_evidence_pair(combined, claim_text, overlap=overlap, tier=tier)
        alive_death_conflict = _has_alive_death_conflict(claim_text, combined)
        if alive_death_conflict:
            nli = {"entailment": 0.04, "neutral": 0.08, "contradiction": 0.88, "label": "contradiction", "available": True}
        has_debunk_cue = (
            not claim_has_negation
            and (bool(DEBUNK_PATTERNS.search(combined)) or alive_death_conflict)
            and (relevance >= 0.40 or nli["contradiction"] >= 0.25 or alive_death_conflict)
        )
        has_confirm_cue = (
            not alive_death_conflict
            and bool(CONFIRM_PATTERNS.search(combined))
            and (relevance >= 0.40 or nli["entailment"] >= 0.30)
        )

        allow_nli_contradiction = tier in ("fact_checker", "scientific_authority", "established_news") or has_debunk_cue

        if has_debunk_cue or (allow_nli_contradiction and nli["contradiction"] > nli["entailment"] + 0.18 and nli["contradiction"] > 0.55):
            stance = "contradicting"
            eff = max(nli["contradiction"], 0.85 if has_debunk_cue else nli["contradiction"])
            contradict_score += weight * eff
            if has_debunk_cue and tier in ("fact_checker", "scientific_authority", "established_news"):
                fact_check_false_hits += 1
            nli_conf = round(eff, 3)
        elif not alive_death_conflict and (has_confirm_cue or (nli["entailment"] > nli["contradiction"] + 0.15 and nli["entailment"] > 0.45)):
            stance = "supporting"
            eff = max(nli["entailment"], 0.80 if has_confirm_cue else nli["entailment"])
            support_score += weight * eff
            if has_confirm_cue and tier in ("fact_checker", "scientific_authority"):
                fact_check_true_hits += 1
            nli_conf = round(eff, 3)
        else:
            stance = "neutral"
            nli_conf = round(max(nli["entailment"], nli["contradiction"], nli["neutral"]), 3)

        scored_evidence.append({
            **item,
            "stance": stance,
            "overlap": round(overlap, 3),
            "nli_confidence": nli_conf,
            "nli_entailment": round(nli["entailment"], 3),
            "nli_contradiction": round(nli["contradiction"], 3),
            "nli_neutral": round(nli["neutral"], 3),
            "debunk_cue": has_debunk_cue,
        })

    return {
        "scored_evidence": scored_evidence,
        "relevant_count": relevant_count,
        "support_score": round(support_score, 4),
        "contradict_score": round(contradict_score, 4),
        "fact_check_false_hits": fact_check_false_hits,
        "fact_check_true_hits": fact_check_true_hits,
    }

"""
Real-world 3-class Natural Language Inference (NLI) claim-evidence verifier.
Uses cross-encoder/nli-deberta-v3-small (contradiction / entailment / neutral)
with tier-aware relevance gating to prevent entity-mismatch false contradictions.
"""
import re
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
        logger.warning(f"NLI model could not be loaded: {e}")
        _nli_unavailable = True
        return None, None


def score_evidence_pair(premise: str, hypothesis: str) -> Dict[str, Any]:
    tokenizer, model = _load_nli()
    if tokenizer is None or model is None:
        return {"entailment": 0.33, "neutral": 0.34, "contradiction": 0.33, "label": "neutral", "available": False}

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


def _content_word_overlap(claim_text: str, evidence_text: str) -> float:
    stops = {"the", "a", "an", "in", "on", "at", "to", "for", "of", "and", "or", "is", "are", "was", "were", "my", "his", "her"}
    c_words = {w for w in re.findall(r"\b[a-zA-Z0-9]{3,}\b", claim_text.lower()) if w not in stops}
    e_words = {w for w in re.findall(r"\b[a-zA-Z0-9]{3,}\b", evidence_text.lower()) if w not in stops}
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

        # Strict gating: unverified web hits need both high semantic similarity & lexical overlap
        if tier == "web":
            if relevance < 0.48 or overlap < 0.45:
                continue
        else:
            if relevance < 0.34 or overlap < 0.20:
                continue

        relevant_count += 1
        weight = tier_weights.get(tier, 0.75) * (relevance ** 1.3 + 0.3)

        nli = score_evidence_pair(combined, claim_text)
        has_debunk_cue = (
            not claim_has_negation
            and bool(DEBUNK_PATTERNS.search(combined))
            and (relevance >= 0.44 or nli["contradiction"] >= 0.25)
        )
        has_confirm_cue = bool(CONFIRM_PATTERNS.search(combined)) and (relevance >= 0.44 or nli["entailment"] >= 0.30)

        # Unverified web results cannot mark a claim contradicting via NLI alone (prevents comedy/blog entity mismatch)
        allow_nli_contradiction = tier in ("fact_checker", "scientific_authority", "established_news") or has_debunk_cue

        if has_debunk_cue or (allow_nli_contradiction and nli["contradiction"] > nli["entailment"] + 0.18 and nli["contradiction"] > 0.55):
            stance = "contradicting"
            eff = max(nli["contradiction"], 0.85 if has_debunk_cue else nli["contradiction"])
            contradict_score += weight * eff
            if has_debunk_cue and tier in ("fact_checker", "scientific_authority", "established_news"):
                fact_check_false_hits += 1
            nli_conf = round(eff, 3)
        elif has_confirm_cue or (nli["entailment"] > nli["contradiction"] + 0.15 and nli["entailment"] > 0.45):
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

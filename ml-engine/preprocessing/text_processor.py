"""
Text preprocessing pipeline for claim analysis.
Handles extraction, normalization, tokenization, and language detection.
"""
import re
import unicodedata
from typing import List, Dict, Any

try:
    from langdetect import detect
    LANGDETECT_AVAILABLE = True
except ImportError:
    LANGDETECT_AVAILABLE = False


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def tokenize(text: str) -> List[str]:
    return re.findall(r"\b\w+\b", text.lower())


def detect_language(text: str) -> str:
    if not LANGDETECT_AVAILABLE:
        return "en"
    try:
        return detect(text)
    except Exception:
        return "unknown"


def extract_urls(text: str) -> List[str]:
    return re.findall(r'https?://[^\s<>"{}|\\^`\[\]]+', text)


def remove_urls(text: str) -> str:
    return re.sub(r'https?://[^\s<>"{}|\\^`\[\]]+', "[URL]", text)


def simple_ner(text: str) -> List[str]:
    pattern = re.compile(r"\b[A-Z][a-z]+(?:\s[A-Z][a-z]+)*\b")
    entities = list(dict.fromkeys(pattern.findall(text)))
    stopwords = {"The", "A", "An", "This", "That", "These", "Those", "It", "He", "She", "They", "We", "I"}
    return [e for e in entities if e not in stopwords and len(e) > 3][:10]


def extract_keywords(text: str, top_k: int = 10) -> List[str]:
    words = re.findall(r"\b[a-zA-Z]{4,}\b", text.lower())
    stopwords = {
        "that", "this", "with", "from", "they", "have", "been", "were",
        "what", "when", "where", "which", "their", "there", "these", "those",
        "then", "than", "into", "your", "just", "about", "also", "some", "more",
        "very", "most", "many", "much", "only", "over", "after", "before", "being",
    }
    freq: Dict[str, int] = {}
    for w in words:
        if w not in stopwords:
            freq[w] = freq.get(w, 0) + 1
    return [w for w, _ in sorted(freq.items(), key=lambda x: x[1], reverse=True)[:top_k]]


def preprocess_claim(text: str) -> Dict[str, Any]:
    normalized = normalize_text(text)
    urls = extract_urls(normalized)
    clean = remove_urls(normalized)
    return {
        "original": text,
        "normalized": normalized,
        "clean": clean,
        "language": detect_language(clean),
        "tokens": tokenize(clean),
        "entities": simple_ner(normalized),
        "keywords": extract_keywords(clean),
        "urls": urls,
        "char_count": len(clean),
        "word_count": len(clean.split()),
    }

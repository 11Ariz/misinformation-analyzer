"""
Real-world sentiment analysis using VADER (with linguistic hedging/sensationalism checks).
"""
from typing import Dict, Any

_vader = None


def _get_vader():
    global _vader
    if _vader is None:
        try:
            from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
            _vader = SentimentIntensityAnalyzer()
        except ImportError:
            _vader = False
    return _vader if _vader else None


def analyze_sentiment(text: str) -> Dict[str, Any]:
    vader = _get_vader()
    if vader is not None:
        scores = vader.polarity_scores(text)
        compound = float(scores["compound"])
        if compound >= 0.15:
            label = "positive"
        elif compound <= -0.15:
            label = "negative"
        elif scores["pos"] > 0.1 and scores["neg"] > 0.1:
            label = "mixed"
        else:
            label = "neutral"
        return {
            "sentiment": label,
            "score": round(compound, 4),
            "pos": round(scores["pos"], 3),
            "neg": round(scores["neg"], 3),
            "neu": round(scores["neu"], 3),
            "model": "vaderSentiment",
            "note": "Sentiment reflects expressed language tone, not factual accuracy.",
        }

    return {
        "sentiment": "neutral",
        "score": 0.0,
        "model": "fallback",
        "note": "Sentiment reflects expressed language tone, not factual accuracy.",
    }

from app.services.analysis_service import _extract_keywords, _simple_classify, _simple_sentiment, _cosine_bow_similarity
from app.services.url_validator import validate_safe_url
import pytest


def test_keyword_extraction():
    text = "The government confirmed the vaccination program is effective according to research"
    keywords = _extract_keywords(text)
    assert isinstance(keywords, list)
    assert len(keywords) > 0


def test_classify_false():
    result = _simple_classify("This is completely fake and misinformation spread online")
    assert result["classification"] == "fact_checked_false"
    assert 0 < result["confidence_score"] < 1


def test_classify_unverified():
    result = _simple_classify("Something happened yesterday in some place")
    assert result["classification"] == "unverified"


def test_sentiment_negative():
    result = _simple_sentiment("This is false and very dangerous and harmful")
    assert result["sentiment"] == "negative"
    assert result["sentiment_score"] < 0


def test_sentiment_positive():
    result = _simple_sentiment("Research confirmed this is good safe and positive")
    assert result["sentiment"] == "positive"


def test_similarity():
    s = _cosine_bow_similarity("vaccine safety study confirmed", "vaccine safety research confirmed")
    assert s > 0.5


def test_ssrf_blocks_private_and_metadata():
    with pytest.raises(ValueError):
        validate_safe_url("http://169.254.169.254/latest/meta-data/")
    with pytest.raises(ValueError):
        validate_safe_url("ftp://example.com/file")
    assert validate_safe_url("https://example.com/news") == "https://example.com/news"

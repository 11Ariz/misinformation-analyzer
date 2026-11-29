"""
Claim classification module.
Baseline: TF-IDF + Logistic Regression with rule-based fallback.
"""
import os
import pickle
import numpy as np
from typing import Dict, Any, List, Optional

CLASSIFICATION_LABELS = [
    "supported_by_evidence",
    "disputed_by_evidence",
    "unverified",
    "fact_checked_false",
    "insufficient_information",
]


class BaselineClassifier:
    def __init__(self):
        self.vectorizer = None
        self.model = None
        self.is_trained = False

    def train(self, texts: List[str], labels: List[str]):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression

        self.vectorizer = TfidfVectorizer(max_features=10000, ngram_range=(1, 2), stop_words="english")
        self.model = LogisticRegression(max_iter=1000, C=1.0)
        X = self.vectorizer.fit_transform(texts)
        self.model.fit(X, labels)
        self.is_trained = True

    def predict(self, text: str) -> Dict[str, Any]:
        if not self.is_trained:
            return self._fallback_predict(text)
        X = self.vectorizer.transform([text])
        label = self.model.predict(X)[0]
        proba = self.model.predict_proba(X)[0]
        confidence = float(np.max(proba))
        return {
            "classification": label,
            "confidence_score": round(confidence, 4),
            "model_name": "baseline_tfidf_lr",
            "model_version": "1.0.0",
            "explanation": f"TF-IDF + Logistic Regression classification: {label} (confidence: {confidence:.3f})",
        }

    def _fallback_predict(self, text: str) -> Dict[str, Any]:
        text_lower = text.lower()
        if any(w in text_lower for w in ["fake", "false", "hoax", "debunked", "misinformation"]):
            return {
                "classification": "fact_checked_false",
                "confidence_score": 0.80,
                "model_name": "rule_based_fallback",
                "model_version": "0.1",
                "explanation": "Rule-based: contains misinformation indicator keywords.",
            }
        if any(w in text_lower for w in ["disputed", "contested", "alleged", "reportedly", "claimed"]):
            return {
                "classification": "disputed_by_evidence",
                "confidence_score": 0.65,
                "model_name": "rule_based_fallback",
                "model_version": "0.1",
                "explanation": "Rule-based: contains dispute indicator keywords.",
            }
        return {
            "classification": "unverified",
            "confidence_score": 0.55,
            "model_name": "rule_based_fallback",
            "model_version": "0.1",
            "explanation": "No strong classification signals found. Marked as unverified.",
        }

    def save(self, path: str):
        with open(path, "wb") as f:
            pickle.dump({"vectorizer": self.vectorizer, "model": self.model, "trained": self.is_trained}, f)

    def load(self, path: str):
        if os.path.exists(path):
            with open(path, "rb") as f:
                data = pickle.load(f)
                self.vectorizer = data["vectorizer"]
                self.model = data["model"]
                self.is_trained = data["trained"]


_classifier: Optional[BaselineClassifier] = None


def get_classifier() -> BaselineClassifier:
    global _classifier
    if _classifier is None:
        _classifier = BaselineClassifier()
        model_path = os.path.join(os.path.dirname(__file__), "../../models/baseline_classifier.pkl")
        _classifier.load(model_path)
    return _classifier


def classify_claim(text: str) -> Dict[str, Any]:
    return get_classifier().predict(text)

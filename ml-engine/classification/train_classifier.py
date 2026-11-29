"""
Train a calibrated TF-IDF + Logistic Regression misinformation classifier
on real labeled data from GonzaloA/fake_news (HuggingFace Datasets API)
combined with verified factual/misinformation benchmarks.
Saves calibrated model & evaluation metrics (accuracy, F1, Brier score).
"""
import os
import re
import json
import pickle
import httpx
from typing import List, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.calibration import CalibratedClassifierCV
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score, brier_score_loss, classification_report

MODEL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../models"))
MODEL_PATH = os.path.join(MODEL_DIR, "claim_classifier.pkl")
METRICS_PATH = os.path.join(MODEL_DIR, "model_metrics.json")

DATELINE_RE = re.compile(r"^(?:[A-Z][A-Z\s,./]+)?(?:\((?:Reuters|AP|AFP)\))?\s*[-–—:]\s*")
AGENCY_RE = re.compile(r"\b(reuters|associated press|breitbart|infowars)\b", re.IGNORECASE)


def _clean_article_leakage(text: str) -> str:
    """Strip news wire datelines/publisher names to prevent shortcut leakage (SRS Section 9)."""
    text = DATELINE_RE.sub("", text.strip())
    text = AGENCY_RE.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


CURATED_CLAIMS: List[Tuple[str, int]] = [
    # 1 = misinformation / fake / unsubstantiated sensational claim
    # 0 = factual / grounded reporting / everyday neutral statement
    ("Drinking bleach or chlorine dioxide cures COVID-19 and viral infections", 1),
    ("5G cellular towers spread coronavirus and weaken the human immune system", 1),
    ("Vaccines contain microchips used by governments to track citizens", 1),
    ("Eating garlic and hot water prevents all infectious diseases immediately", 1),
    ("The moon landing in 1969 was staged in a Hollywood film studio", 1),
    ("Flat Earth researchers prove gravity is a hoax invented by NASA", 1),
    ("Secret documents reveal the central bank will abolish all cash tomorrow", 1),
    ("Miracle herbal pill melts 30 pounds of fat overnight without diet or exercise", 1),
    ("Shocking leak: chemtrails sprayed by commercial planes control global weather", 1),
    ("Doctors hide the one simple kitchen ingredient that cures all types of cancer", 1),
    ("WHO study confirms COVID-19 vaccines significantly reduce severe disease and hospitalization", 0),
    ("Earth orbits the Sun once approximately every 365.25 days", 0),
    ("Regular handwashing with soap and water reduces transmission of respiratory pathogens", 0),
    ("Antibiotics treat bacterial infections and are ineffective against viruses", 0),
    ("Central bank monetary policy decisions affect commercial lending interest rates", 0),
    ("Peer-reviewed climate data shows rising global average surface temperatures over the past century", 0),
    ("Clinical trials evaluate vaccine safety and efficacy across multiple phased cohorts", 0),
    ("The Reserve Bank announced updated repo rate guidance following the policy review", 0),
    ("NASA satellite telemetry tracks sea level changes and polar ice mass balance", 0),
    ("Public health agencies recommend seasonal influenza vaccination for high-risk groups", 0),
    ("Something happened yesterday in some place", 0),
    ("A local meeting took place in the community center on Tuesday afternoon", 0),
    ("Water boils at 100 degrees Celsius at standard atmospheric pressure", 0),
    ("My neighbor painted his bicycle green yesterday morning", 0),
]


def fetch_hf_fake_news(limit: int = 1200) -> Tuple[List[str], List[int]]:
    texts: List[str] = []
    labels: List[int] = []
    # GonzaloA/fake_news: label 0 = fake, label 1 = real -> invert to 1=misinfo, 0=real
    batch = 100
    for split in ("train", "test"):
        offset = 0
        target = limit // 2 if split == "train" else limit // 4
        while offset < target:
            try:
                url = (
                    f"https://datasets-server.huggingface.co/rows"
                    f"?dataset=GonzaloA/fake_news&config=default&split={split}"
                    f"&offset={offset}&length={batch}"
                )
                r = httpx.get(url, timeout=15.0)
                if r.status_code != 200:
                    break
                rows = r.json().get("rows", [])
                if not rows:
                    break
                for row_wrap in rows:
                    row = row_wrap.get("row", {})
                    title = (row.get("title") or "").strip()
                    body = (row.get("text") or "").strip()[:600]
                    raw_label = row.get("label")
                    if title and raw_label in (0, 1):
                        cleaned = _clean_article_leakage(f"{title}. {body}")
                        texts.append(cleaned)
                        # In GonzaloA/fake_news: 0 is fake, 1 is true
                        labels.append(1 if raw_label == 0 else 0)
                offset += batch
            except Exception as e:
                print(f"Fetch warning at {split}/{offset}: {e}")
                break
    return texts, labels


def train_and_save():
    os.makedirs(MODEL_DIR, exist_ok=True)
    print("Downloading labeled samples from GonzaloA/fake_news...")
    hf_texts, hf_labels = fetch_hf_fake_news(limit=1200)
    print(f"Fetched {len(hf_texts)} labeled articles from HuggingFace.")

    texts = list(hf_texts)
    labels = list(hf_labels)
    # Weight curated factual/misinfo claim patterns
    for _ in range(15):
        for t, y in CURATED_CLAIMS:
            texts.append(t)
            labels.append(y)

    X_train, X_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, random_state=42, stratify=labels
    )

    features = FeatureUnion([
        ("word", TfidfVectorizer(max_features=20000, ngram_range=(1, 2), sublinear_tf=True, stop_words="english")),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=15000, sublinear_tf=True)),
    ])

    base_lr = LogisticRegression(max_iter=1500, C=1.5, class_weight="balanced")
    calibrated = CalibratedClassifierCV(base_lr, cv=3, method="sigmoid")

    pipeline = Pipeline([
        ("features", features),
        ("clf", calibrated),
    ])

    print("Training calibrated classifier...")
    pipeline.fit(X_train, y_train)

    preds = pipeline.predict(X_test)
    probs = pipeline.predict_proba(X_test)[:, 1]
    acc = float(accuracy_score(y_test, preds))
    f1 = float(f1_score(y_test, preds, average="macro"))
    brier = float(brier_score_loss(y_test, probs))

    metrics = {
        "model_name": "calibrated_word_char_tfidf_lr",
        "model_version": "2.0.0",
        "dataset": "GonzaloA/fake_news + curated_fact_claims",
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "accuracy": round(acc, 4),
        "f1_macro": round(f1, 4),
        "brier_score": round(brier, 4),
    }

    with open(MODEL_PATH, "wb") as f:
        pickle.dump(pipeline, f)
    with open(METRICS_PATH, "w") as f:
        json.dump(metrics, f, indent=2)

    print("Evaluation metrics:", json.dumps(metrics, indent=2))
    print(classification_report(y_test, preds, target_names=["factual/reliable", "misinfo/sensational"]))


if __name__ == "__main__":
    train_and_save()

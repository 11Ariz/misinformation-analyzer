import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from importlib import import_module

# Test ml-engine modules
import importlib.util


def _load_module(name: str, rel_path: str):
    path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../..", rel_path))
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_text_processor():
    tp = _load_module("text_processor", "ml-engine/preprocessing/text_processor.py")
    res = tp.preprocess_claim("Breaking News: Check https://example.com for details about New Delhi!")
    assert res["word_count"] > 0
    assert "https://example.com" in res["urls"]
    assert "[URL]" in res["clean"]


def test_baseline_classifier_train_and_predict():
    clf_mod = _load_module("classifier", "ml-engine/classification/classifier.py")
    clf = clf_mod.BaselineClassifier()
    texts = [
        "This is a confirmed official study from WHO",
        "Official research verified this vaccine is safe",
        "Fake hoax fabricated lie spreading online",
        "Debunked false misinformation claim about cure",
    ]
    labels = ["supported_by_evidence", "supported_by_evidence", "fact_checked_false", "fact_checked_false"]
    clf.train(texts, labels)
    pred = clf.predict("Fake hoax misinformation claim")
    assert pred["classification"] == "fact_checked_false"
    assert pred["confidence_score"] > 0.4


def test_anomaly_detector():
    det = _load_module("detector", "ml-engine/anomaly_detection/detector.py")
    counts = [10, 12, 11, 9, 10, 11, 12, 10, 9, 11, 95]
    res = det.analyze_propagation_anomalies(counts)
    assert res["total_flagged"] >= 1
    assert res["anomalies"][0]["index"] == 10


def test_graph_builder():
    gb = _load_module("graph_builder", "ml-engine/graph_analytics/graph_builder.py")
    nodes = [{"id": "n1", "type": "claim"}, {"id": "n2", "type": "source"}, {"id": "n3", "type": "account"}]
    edges = [{"source": "n1", "target": "n2"}, {"source": "n2", "target": "n3"}]
    G = gb.build_propagation_graph(nodes, edges)
    metrics = gb.compute_centrality_metrics(G)
    assert metrics["node_count"] == 3
    assert metrics["edge_count"] == 2
    comms = gb.detect_communities(G)
    assert len(comms) == 3

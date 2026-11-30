"""
Anomaly detection for claim propagation activity.
Uses pure Python statistics + optional scikit-learn Isolation Forest (no hard numpy dependency).
"""
import math
from typing import List, Dict, Any, Tuple


def z_score_detection(values: List[float], threshold: float = 2.5) -> List[Tuple[int, float]]:
    if len(values) < 3:
        return []
    mean = sum(values) / len(values)
    variance = sum((x - mean) ** 2 for x in values) / len(values)
    std = math.sqrt(variance)
    if std == 0.0:
        return []
    return [(i, abs(values[i] - mean) / std) for i in range(len(values)) if abs(values[i] - mean) / std > threshold]


def isolation_forest_detection(values: List[float], contamination: float = 0.1) -> List[int]:
    try:
        import numpy as np
        from sklearn.ensemble import IsolationForest
        if len(values) < 10:
            return []
        arr = np.array(values, dtype=float).reshape(-1, 1)
        clf = IsolationForest(contamination=contamination, random_state=42)
        predictions = clf.fit_predict(arr)
        return [i for i, p in enumerate(predictions) if p == -1]
    except Exception:
        return [i for i, _ in z_score_detection(values)]


def moving_average_spike(values: List[float], window: int = 7, multiplier: float = 2.0) -> List[int]:
    if len(values) < window + 1:
        return []
    anomalies = []
    for i in range(window, len(values)):
        avg = sum(values[i - window : i]) / window
        if avg > 0 and values[i] > avg * multiplier:
            anomalies.append(i)
    return anomalies


def analyze_propagation_anomalies(daily_counts: List[float]) -> Dict[str, Any]:
    if not daily_counts or len(daily_counts) < 3:
        return {"anomalies": [], "summary": "Insufficient data for anomaly detection"}

    z_anomalies = z_score_detection(daily_counts)
    spike_anomalies = moving_average_spike(daily_counts)
    all_anomalous = set([i for i, _ in z_anomalies] + spike_anomalies)

    results = []
    for idx in all_anomalous:
        z_val = next((z for i, z in z_anomalies if i == idx), 0.0)
        is_spike = idx in spike_anomalies
        score = min(1.0, (z_val / 5.0 + (0.5 if is_spike else 0.0)))
        severity = "high" if score > 0.7 else "medium" if score > 0.4 else "low"
        results.append({
            "index": idx,
            "value": daily_counts[idx],
            "anomaly_score": round(score, 3),
            "severity": severity,
            "reasons": {
                "z_score_flagged": z_val > 0,
                "z_score": round(z_val, 2),
                "moving_average_spike": is_spike,
            },
        })

    results.sort(key=lambda x: x["anomaly_score"], reverse=True)
    return {"anomalies": results, "total_flagged": len(results), "data_points": len(daily_counts)}

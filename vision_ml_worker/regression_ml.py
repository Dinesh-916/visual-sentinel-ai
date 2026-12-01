import os
from typing import Dict, Any
import numpy as np
from sklearn.ensemble import IsolationForest

ML_ANOMALY_THRESHOLD = float(os.getenv("ML_ANOMALY_THRESHOLD", "0.65"))


def score_release_regression(
    page_load_ms: float,
    console_error_count: int,
    dom_node_count: int,
    visual_defect_count: int,
    baseline_load_ms: float = 750.0,
    baseline_dom_nodes: int = 250,
) -> Dict[str, Any]:
    """
    Classic ML Gate (IsolationForest + normalized drift scoring).
    Filters healthy builds locally so expensive LLM agents only run on real regressions.
    """
    rng = np.random.default_rng(seed=42)
    synthetic_healthy = np.column_stack([
        rng.normal(loc=baseline_load_ms, scale=max(baseline_load_ms * 0.15, 50.0), size=80),
        np.zeros(80),
        rng.normal(loc=baseline_dom_nodes, scale=max(baseline_dom_nodes * 0.12, 15.0), size=80),
        np.zeros(80),
    ])

    clf = IsolationForest(contamination=0.05, random_state=42)
    clf.fit(synthetic_healthy)

    current_vec = np.array([[page_load_ms, console_error_count, dom_node_count, visual_defect_count]])
    raw_decision = float(clf.decision_function(current_vec)[0])

    # Normalize into a 0.0 - 1.0 risk score (higher = stronger regression signal)
    ml_risk = float(np.clip(0.5 - raw_decision, 0.0, 1.0))

    # Boost score deterministically when hard visual defects or JS console errors appear
    if visual_defect_count > 0:
        ml_risk = max(ml_risk, min(0.75 + 0.08 * visual_defect_count, 0.99))
    if console_error_count > 0:
        ml_risk = max(ml_risk, min(0.70 + 0.05 * console_error_count, 0.98))

    is_anomaly = bool(ml_risk >= ML_ANOMALY_THRESHOLD)

    return {
        "ml_anomaly_score": round(ml_risk, 4),
        "is_anomaly": is_anomaly,
        "threshold": ML_ANOMALY_THRESHOLD,
    }

"""Pipeline 1 — Stage 6 Dynamic Weighted Evidence Aggregation & Normalization."""
from __future__ import annotations
import json
from typing import Dict, Optional

def aggregate_stage6_evidence(
    scores: Dict[str, Optional[float]],
    statuses: Dict[str, str],
    weights: Dict[str, float],
    min_applicable_weight: float = 0.40,
) -> Dict[str, object]:
    """
    Compute R = sum(w_i * s_i for i in A) / sum(w_i for i in A).
    Unavailable or NOT_APPLICABLE evidence is NEVER treated as zero risk.
    """
    applicable = {}
    excluded = {}
    for k, w in weights.items():
        st = statuses.get(k, "UNAVAILABLE").upper()
        sc = scores.get(k)
        if st == "OK" and sc is not None:
            applicable[k] = {"weight": float(w), "score": float(sc)}
        else:
            excluded[k] = st

    w_sum = sum(v["weight"] for v in applicable.values())
    if w_sum < min_applicable_weight or w_sum <= 0.0:
        return {
            "aggregate_risk_score": None,
            "preliminary_outcome": "INCONCLUSIVE",
            "applicable_weight_sum": round(w_sum, 4),
            "applicable_sources": list(applicable.keys()),
            "excluded_sources": excluded,
            "human_verification_required": True,
        }

    r_score = sum(v["weight"] * v["score"] for v in applicable.values()) / w_sum
    if r_score < 0.35:
        outcome = "LOW_RISK"
    elif r_score < 0.65:
        outcome = "MEDIUM_RISK"
    else:
        outcome = "HIGH_RISK"

    return {
        "aggregate_risk_score": round(r_score, 6),
        "preliminary_outcome": outcome,
        "applicable_weight_sum": round(w_sum, 4),
        "applicable_sources": list(applicable.keys()),
        "excluded_sources": excluded,
        "human_verification_required": True,
    }

def main() -> None:
    demo = aggregate_stage6_evidence(
        scores={"stage4b_efficientnetv2s_document": 0.72, "noiseprint_pp": 0.61, "orb_ransac": 0.20, "ela": None, "metadata": None},
        statuses={"stage4b_efficientnetv2s_document": "OK", "noiseprint_pp": "OK", "orb_ransac": "OK", "ela": "NOT_APPLICABLE", "metadata": "NOT_APPLICABLE"},
        weights={"stage4b_efficientnetv2s_document": 0.40, "noiseprint_pp": 0.15, "orb_ransac": 0.15, "ela": 0.15, "metadata": 0.15},
    )
    print(json.dumps(demo, indent=2))

if __name__ == "__main__":
    main()

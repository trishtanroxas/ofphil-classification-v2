"""
Unified Pipeline 2 Orchestrator & Decision-Level Soft-Voting Fusion Service.

Implements the consolidated Pipeline 2 workflow:
1. Pre/Post Interview Semantic Analysis (SBERT v3 + Random Forest v1.0.0) & 4D Weighted Rubric Scoring
2. Socioeconomic & Medical Feature Engineering
3. Feature-Level Multimodal Fusion (Visual + Textual + Structured)
4. Eligibility Classification via CatBoost + Explainable Boosting Machine (EBM)
5. Decision-Level Soft-Voting Fusion:
      P(Eligible) = 0.50 * P_CatBoost(Eligible) + 0.50 * P_EBM(Eligible)
   STRICT RULE: Random Forest interview probabilities are NEVER averaged into eligibility soft voting.
6. Decision-support recommendation preserving MSW final authority (never auto-rejects patients).
"""
from __future__ import annotations

import json
import logging
import sys
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd


class FoldSafePreprocessor:
    """Compatibility unpickling shim for models/pipeline_3_unified/preprocessor_unified.joblib."""

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        for col in getattr(self, "num_cols", []):
            if col in out.columns:
                out[col] = pd.to_numeric(out[col], errors="coerce").fillna(
                    getattr(self, "medians_", {}).get(col, 0.0)
                )
        cat_cols = getattr(self, "cat_cols", [])
        if cat_cols and hasattr(self, "encoder_"):
            cat_df = out[cat_cols].fillna("Missing").astype(str)
            out[cat_cols] = self.encoder_.transform(cat_df)
        return out

from app.services.interview_scoring_service import (
    InterviewConsistencyAssessmentResult,
    evaluate_interview_assessment,
)
from app.services.multimodal_fusion_service import (
    MultimodalPatientFeatureVector,
    multimodal_fusion_service,
)

logger = logging.getLogger("Pipeline2Orchestrator")

PROJECT_ROOT = Path(__file__).resolve().parents[3]
ELIGIBILITY_MODEL_DIR = PROJECT_ROOT / "models" / "pipeline_2" / "eligibility_classification" / "unified"


class Pipeline2OrchestratorService:
    """Singleton orchestrator for consolidated Pipeline 2 inference and 50/50 CatBoost+EBM Soft Voting."""

    def __init__(self, model_dir: Path = ELIGIBILITY_MODEL_DIR):
        self.model_dir = Path(model_dir)
        self._lock = threading.Lock()
        self._loaded = False
        self._load_error: Optional[str] = None
        self._config: Optional[Dict[str, Any]] = None
        self._catboost: Any = None
        self._ebm: Any = None
        self._preprocessor: Any = None

    def _ensure_loaded(self) -> bool:
        if self._loaded:
            return self._catboost is not None and self._ebm is not None
        with self._lock:
            if self._loaded:
                return self._catboost is not None and self._ebm is not None
            try:
                cfg_path = self.model_dir / "ensemble_config.json"
                cb_path = self.model_dir / "catboost_unified.cbm"
                ebm_path = self.model_dir / "ebm_unified.joblib"
                prep_path = self.model_dir / "preprocessor_unified.joblib"

                with open(cfg_path, encoding="utf-8") as f:
                    self._config = json.load(f)

                from catboost import CatBoostClassifier

                cb = CatBoostClassifier()
                cb.load_model(str(cb_path))
                self._catboost = cb
                self._ebm = joblib.load(ebm_path)
                main_mod = sys.modules.get("__main__")
                if main_mod is not None and not hasattr(main_mod, "FoldSafePreprocessor"):
                    setattr(main_mod, "FoldSafePreprocessor", FoldSafePreprocessor)
                self._preprocessor = joblib.load(prep_path)
                self._load_error = None
                logger.info("Loaded Pipeline 2 Eligibility Models (CatBoost + EBM Soft-Voting Ensemble).")
            except Exception as exc:
                self._catboost = None
                self._ebm = None
                self._preprocessor = None
                self._load_error = str(exc)
                logger.warning("Eligibility models unavailable: %s", exc)
            finally:
                self._loaded = True
            return self._catboost is not None and self._ebm is not None

    @property
    def eligibility_models_available(self) -> bool:
        return self._ensure_loaded()

    def predict_eligibility_soft_voting(
        self,
        fused_vector: MultimodalPatientFeatureVector,
    ) -> Dict[str, Any]:
        """
        Run CatBoost + EBM eligibility inference and apply 50/50 Soft-Voting Decision Fusion.
        Strictly uses only CatBoost and EBM probabilities (never Random Forest).
        """
        if not self._ensure_loaded() or self._config is None:
            return {
                "status": "MODEL_UNAVAILABLE",
                "error": self._load_error,
                "msw_final_authority": True,
            }

        feature_cols: List[str] = self._config["feature_cols"]
        num_cols: List[str] = self._config["num_cols"]
        cat_cols: List[str] = self._config["cat_cols"]
        threshold = float(self._config.get("dev_selected_thresholds", {}).get("Ensemble", 0.49))

        preds = fused_vector.structured_modality.predictors
        doc_avail = fused_vector.visual_modality.document_availability

        row: Dict[str, Any] = {}
        for col in feature_cols:
            val = preds.get(col)
            if val is None and col in doc_avail:
                val = doc_avail[col]
            if col in num_cols:
                try:
                    row[col] = float(val) if (val is not None and str(val).strip() != "") else np.nan
                except (TypeError, ValueError):
                    row[col] = np.nan
            else:
                row[col] = str(val).strip() if (val is not None and str(val).strip() != "") else "Missing"

        X_df = pd.DataFrame([row], columns=feature_cols)

        try:
            # CatBoost expects raw categorical strings / numeric values
            cb_prob = float(self._catboost.predict_proba(X_df)[0, 1])

            # EBM uses the unified preprocessor
            X_ebm = self._preprocessor.transform(X_df)
            ebm_prob = float(self._ebm.predict_proba(X_ebm)[0, 1])

            # Strict 50/50 Decision-Level Soft Voting (CatBoost + EBM ONLY)
            ensemble_prob = round(0.50 * cb_prob + 0.50 * ebm_prob, 4)
            predicted_label = "Eligible" if ensemble_prob >= threshold else "Ineligible"

            return {
                "status": "EVALUATED",
                "predicted_eligibility": predicted_label,
                "ensemble_probability_eligible": ensemble_prob,
                "decision_threshold": threshold,
                "catboost_probability_eligible": round(cb_prob, 4),
                "ebm_probability_eligible": round(ebm_prob, 4),
                "voting_weights": {"CatBoost": 0.50, "EBM": 0.50},
                "random_forest_in_eligibility_vote": False,
                "model_scope_note": (
                    "CatBoost and EBM checkpoints were trained on validated structured socioeconomic, medical, "
                    "and document-availability features. Interview SBERT-RF and Pipeline 1 visual findings are "
                    "consolidated alongside this recommendation for MSW review."
                ),
                "msw_final_authority": True,
                "auto_rejection_disabled": True,
            }
        except Exception as exc:
            logger.exception("Eligibility soft-voting inference error: %s", exc)
            return {
                "status": "INFERENCE_ERROR",
                "error": "Eligibility inference could not be completed; proceed with manual MSW review.",
                "msw_final_authority": True,
            }

    def run_pipeline2(
        self,
        anonymous_case_id: str,
        interview_answers: List[Dict[str, Any]],
        structured_inputs: Dict[str, Any],
        visual_evidence: Optional[Dict[str, Any]] = None,
        clarification_items: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Execute end-to-end consolidated Pipeline 2 workflow."""
        # 1. Interview Semantic Assessment (SBERT v3 + RF v1.0.0 + 4D Rubric)
        inc = structured_inputs.get("monthly_family_income")
        hh = structured_inputs.get("household_size")
        exp = None
        if structured_inputs.get("monthly_household_obligations_expenses") is not None or structured_inputs.get("monthly_utility_expenses") is not None:
            exp = float(structured_inputs.get("monthly_household_obligations_expenses") or 0.0) + float(
                structured_inputs.get("monthly_utility_expenses") or 0.0
            )
        tx = structured_inputs.get("cost_of_treatment")

        interview_result: InterviewConsistencyAssessmentResult = evaluate_interview_assessment(
            interview_answers=interview_answers,
            clarification_items=clarification_items,
            patient_id=anonymous_case_id,
            total_household_income=float(inc) if inc is not None else None,
            household_size=int(hh) if hh is not None else None,
            monthly_expenses=exp,
            estimated_treatment_cost=float(tx) if tx is not None else None,
        )

        # 2. Feature-Level Multimodal Fusion
        fused_vector = multimodal_fusion_service.build_feature_vector(
            anonymous_case_id=anonymous_case_id,
            structured_inputs=structured_inputs,
            visual_evidence=visual_evidence,
            interview_result=interview_result,
        )

        # 3. Decision-Level Soft-Voting Eligibility Classification (CatBoost 50% + EBM 50%)
        eligibility_result = self.predict_eligibility_soft_voting(fused_vector)

        return {
            "pipeline_architecture": "OFPHIL Two-Pipeline Hybrid Multimodal Fusion v2.0",
            "anonymous_case_id": anonymous_case_id,
            "interview_assessment": interview_result.model_dump(),
            "multimodal_feature_vector": fused_vector.model_dump(),
            "eligibility_recommendation": eligibility_result,
        }


pipeline2_orchestrator_service = Pipeline2OrchestratorService()

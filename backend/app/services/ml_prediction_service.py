"""
Explainable ML Prediction Service (Phase 05 Final System Alignment).
Supports:
1. Logistic Regression Baseline
2. CatBoost Classifier
3. Explainable Boosting Machine (EBM)
4. Soft-Voting Ensemble (equal weight average 1/3 each)

Strictly uses the 27 approved predictor features (7 numeric, 20 categorical)
with zero prohibited features (target leakage free).
Provides probabilistic estimates and top feature explanations.
Does not replace MSW authority; all predictions require MSW review.
"""
import datetime
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd
import joblib

from app.core.paths import STORAGE_DIR
from app.schemas.ml_schemas import FeatureContribution, MLPredictRequest, MLPredictResponse
from app.shared.logging.logger import get_logger

logger = get_logger("MLPredictionService")

ROOT_DIR = Path(__file__).resolve().parents[3]
MODELS_DIR = ROOT_DIR / "models"
_ELIG_DIR = MODELS_DIR / "pipeline_2" / "eligibility_classification"
# v3 = group-aware retrain on charity-patient-final-503.csv (authentic records only); falls back to the original bundle.
FINAL_23_V3_DIR = _ELIG_DIR / "final_23_predictors_v3_503_grouped"
FINAL_23_DIR = FINAL_23_V3_DIR if (FINAL_23_V3_DIR / "catboost_23.cbm").is_file() else _ELIG_DIR / "final_23_predictors"
UNIFIED_V2_DIR = MODELS_DIR / "pipeline_2" / "eligibility_classification" / "unified_v2_optimized"
PHASE05_DIR = MODELS_DIR / "pipeline_2" / "eligibility_classification" / "phase_05_oof"
TRAINED_DIR = MODELS_DIR / "trained"

SCHEMA_PATH = FINAL_23_DIR / "ensemble_config_23.json"
if not SCHEMA_PATH.exists():
    SCHEMA_PATH = PHASE05_DIR / "phase05_split_and_schema.json"
LR_MODEL_PATH = PHASE05_DIR / "logistic_regression_baseline.joblib"
CB_MODEL_PATH = TRAINED_DIR / "gradient_boosting" / "catboost_model.joblib"
EBM_MODEL_PATH = TRAINED_DIR / "interpretable" / "ebm_model.joblib"

CB23_PATH = FINAL_23_DIR / "catboost_23.cbm"
EBM23_PATH = FINAL_23_DIR / "ebm_23.joblib"
PREP23_PATH = FINAL_23_DIR / "preprocessor_23.joblib"
PLATT23_PATH = FINAL_23_DIR / "platt_calibrators_23.joblib"
CFG23_PATH = FINAL_23_DIR / "ensemble_config_23.json"

ML_HISTORY_FILE = STORAGE_DIR / "ml_predictions_history.json"

_DOC_STATUS_YES = {"YES", "Y", "TRUE", "1", "PRESENT", "VERIFIED", "SUBMITTED"}
_DOC_STATUS_NO = {"NO", "N", "FALSE", "0", "ABSENT", "MISSING", "NONE", "NOT_SUBMITTED"}


_MISSING_STRINGS = {"", "nan", "none", "null", "n/a", "na", "-", "unknown"}
# Training-script document rule (train_eval_final_23_predictors_503*.py): these mean "not submitted"
_DOC_NEGATIVE = {"none", "no", "n", "absent", "missing", "n/a", "na", "0", "false", "not submitted", "not provided",
                 "pending", "not_submitted"}


def _is_missing(val: Any) -> bool:
    if val is None:
        return True
    try:
        if isinstance(val, float) and np.isnan(val):
            return True
    except TypeError:
        pass
    return str(val).strip().lower() in _MISSING_STRINGS


def _parse_num(val: Any) -> float:
    """Mirror of parse_numeric_col() in the training script."""
    if _is_missing(val):
        return float("nan")
    if isinstance(val, (int, float, np.number)):
        return float(val)
    s = str(val).strip().replace(",", "").replace("₱", "").replace("PHP", "").replace("php", "").strip()
    nums = re.findall(r"\d+(?:\.\d+)?", s)
    if not nums:
        return float("nan")
    if len(nums) >= 2 and ("-" in s or "to" in s.lower()):
        return (float(nums[0]) + float(nums[1])) / 2.0
    return float(nums[0])


def _doc_presence(val: Any) -> bool:
    """Mirror of normalize_doc_presence() in the training script: blank or a negative word -> Absent."""
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return False
    s = str(val).strip().lower()
    return bool(s) and s not in _DOC_NEGATIVE


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


class MLPredictionService:
    def __init__(self) -> None:
        self._lr_model = None
        self._cb_model = None
        self._ebm_model = None
        self._cb23_model = None
        self._ebm23_model = None
        self._prep23 = None
        self._platt23: Optional[Dict[str, Any]] = None
        self._cat_lookup: Dict[str, Dict[str, str]] = {}
        self._feature_schema = self._load_schema()

    def _has_final23_bundle(self) -> bool:
        return CB23_PATH.is_file() and EBM23_PATH.is_file() and PREP23_PATH.is_file()

    def _load_schema(self) -> Dict[str, Any]:
        if CFG23_PATH.exists():
            try:
                cfg = json.loads(CFG23_PATH.read_text(encoding="utf-8"))
                if "feature_order" in cfg and "feature_cols" not in cfg:
                    cfg["feature_cols"] = cfg["feature_order"]
                return cfg
            except Exception as e:
                logger.warning(f"Could not load 23-predictor schema: {e}")
        if SCHEMA_PATH.exists():
            try:
                return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
            except Exception as e:
                logger.warning(f"Could not load schema: {e}")
        return {
            "num_cols": [
                "household_size", "number_of_dependents",
                "monthly_family_income", "monthly_household_obligations_expenses",
                "monthly_utility_expenses", "cost_of_treatment",
            ],
            "cat_cols": [
                "employment_status", "residence_status", "housing_condition",
                "sectoral_membership", "disability_status", "diagnosis_severity",
                "type_of_treatment_surgery", "laterality", "patient_clinical_type",
                "assistance_type", "certificate_of_indigency", "proof_of_income_employment",
                "government_id", "utility_bill_document", "referral_letter",
                "philhealth_document", "medical_record_diagnosis_treatment_plan",
            ],
            "feature_cols": [
                "household_size", "number_of_dependents",
                "monthly_family_income", "monthly_household_obligations_expenses",
                "monthly_utility_expenses", "cost_of_treatment",
                "employment_status", "residence_status", "housing_condition",
                "sectoral_membership", "disability_status", "diagnosis_severity",
                "type_of_treatment_surgery", "laterality", "patient_clinical_type",
                "assistance_type", "certificate_of_indigency", "proof_of_income_employment",
                "government_id", "utility_bill_document", "referral_letter",
                "philhealth_document", "medical_record_diagnosis_treatment_plan",
            ],
        }

    def _load_lr(self):
        if self._lr_model is None and LR_MODEL_PATH.exists():
            self._lr_model = joblib.load(LR_MODEL_PATH)
        return self._lr_model

    def _load_cb(self):
        if self._cb_model is None and CB_MODEL_PATH.exists():
            self._cb_model = joblib.load(CB_MODEL_PATH)
        return self._cb_model

    def _load_ebm(self):
        if self._ebm_model is None and EBM_MODEL_PATH.exists():
            self._ebm_model = joblib.load(EBM_MODEL_PATH)
        return self._ebm_model

    def _ensure_final23_loaded(self) -> bool:
        if self._cb23_model is not None and self._ebm23_model is not None and self._prep23 is not None:
            return True
        if not self._has_final23_bundle():
            return False
        try:
            from catboost import CatBoostClassifier

            cb = CatBoostClassifier()
            cb.load_model(str(CB23_PATH))
            ebm = joblib.load(EBM23_PATH)
            prep = joblib.load(PREP23_PATH)
            platt = joblib.load(PLATT23_PATH) if PLATT23_PATH.is_file() else None

            cat_lookup: Dict[str, Dict[str, str]] = {}
            cat_exact: Dict[str, set] = {}
            try:
                enc = prep.named_transformers_["cat"].named_steps["encoder"]
                cat_cols = prep.transformers_[1][2]
                for col, cats in zip(cat_cols, enc.categories_):
                    lk: Dict[str, str] = {}
                    for c in cats:  # keep the first spelling when two categories differ only by case
                        lk.setdefault(str(c).strip().upper(), str(c))
                    cat_lookup[col] = lk
                    cat_exact[col] = {str(c) for c in cats}
            except Exception:
                pass
            self._cat_exact = cat_exact

            self._cb23_model = cb
            self._ebm23_model = ebm
            self._prep23 = prep
            self._platt23 = platt
            self._cat_lookup = cat_lookup
            logger.info("Loaded Pipeline 2 23-predictor CatBoost + EBM calibrated ensemble.")
            return True
        except Exception as exc:
            logger.warning(f"Failed loading 23-predictor bundle: {exc}")
            return False

    @staticmethod
    def _apply_platt(calibrator: Any, p_raw: float) -> float:
        if calibrator is None:
            return float(p_raw)
        clipped = float(np.clip(p_raw, 1e-6, 1.0 - 1e-6))
        logit = np.array([[float(np.log(clipped / (1.0 - clipped)))]], dtype=float)
        return float(calibrator.predict_proba(logit)[0, 1])

    def _normalize_cat_for_23(self, col: str, raw_val: Any) -> Any:
        lookup = self._cat_lookup.get(col, {})
        # Document-presence columns: same rule as the training script (blank / negative -> Absent, else Present)
        if "PRESENT" in lookup or "ABSENT" in lookup:
            return lookup.get("PRESENT", "Present") if _doc_presence(raw_val) else lookup.get("ABSENT", "Absent")
        exact = getattr(self, "_cat_exact", {}).get(col, set())
        if raw_val is not None and str(raw_val).strip() in exact and str(raw_val).strip() != "MISSING":
            return str(raw_val).strip()  # a real training category, even if it reads like "None"
        # Missing values go to the preprocessor's imputer ("MISSING"), exactly as in training
        if _is_missing(raw_val):
            return np.nan
        s = str(raw_val).strip()
        up = s.upper()
        if up in lookup:
            return lookup[up]
        if col == "patient_clinical_type":
            if "NEW" in up and "NEW" in lookup:
                return lookup["NEW"]
            if ("OLD" in up or "FOLLOW" in up) and "OLD" in lookup:
                return lookup["OLD"]
        if col == "assistance_type":
            if "SECOND" in up and "SECOND ASSISTANCE" in lookup:
                return lookup["SECOND ASSISTANCE"]
            if "FIRST" in up and "FIRST ASSISTANCE" in lookup:  # unknown values (e.g. THIRD) stay unknown, as in training
                return lookup["FIRST ASSISTANCE"]
        if up in {"UNKNOWN", "", "NONE", "N/A"} and "MISSING" in lookup:
            return lookup["MISSING"]
        return s if s else "MISSING"

    def get_model_inventory(self) -> Dict[str, Any]:
        final23_ready = self._has_final23_bundle()
        return {
            "production_4tier_enabled": False,
            "active_23_predictor_ready": final23_ready,
            "architecture_phase": "Pipeline 2 — Final 23-Predictor Calibrated CatBoost + EBM" if final23_ready else "Phase 05 Final System Alignment",
            "reason": (
                "23-predictor calibrated CatBoost + EBM soft-voting ensemble is active as supplementary decision support; "
                "final institutional charity classification remains with the MSW."
                if final23_ready
                else "Classifiers await validated deployment assets; MSW review remains authoritative."
            ),
            "candidates": [
                {
                    "candidate": "logistic_regression",
                    "name": "Logistic Regression Baseline (Superseded)",
                    "artifact_exists": LR_MODEL_PATH.exists(),
                    "artifact_path": str(LR_MODEL_PATH.name),
                    "classes": [0, 1],
                    "feature_count": 27,
                    "validated_for_ofphil_4tier": False,
                },
                {
                    "candidate": "catboost",
                    "name": "CatBoost Classifier (23-Predictor, Platt-Calibrated)" if final23_ready else "CatBoost Classifier",
                    "artifact_exists": CB23_PATH.exists() or CB_MODEL_PATH.exists(),
                    "artifact_path": CB23_PATH.name if CB23_PATH.exists() else CB_MODEL_PATH.name,
                    "classes": [0, 1],
                    "feature_count": 23 if final23_ready else 27,
                    "validated_for_ofphil_4tier": False,
                },
                {
                    "candidate": "ebm",
                    "name": "Explainable Boosting Machine (23-Predictor, Platt-Calibrated)" if final23_ready else "Explainable Boosting Machine (EBM)",
                    "artifact_exists": EBM23_PATH.exists() or EBM_MODEL_PATH.exists(),
                    "artifact_path": EBM23_PATH.name if EBM23_PATH.exists() else EBM_MODEL_PATH.name,
                    "classes": [0, 1],
                    "feature_count": 23 if final23_ready else 27,
                    "validated_for_ofphil_4tier": False,
                },
                {
                    "candidate": "ensemble",
                    "name": "50/50 Soft-Voting Ensemble (CatBoost + EBM, 23-Predictor)" if final23_ready else "Soft-Voting Ensemble",
                    "artifact_exists": final23_ready or (LR_MODEL_PATH.exists() and CB_MODEL_PATH.exists() and EBM_MODEL_PATH.exists()),
                    "artifact_path": "final_23_predictors(cb23+ebm23)" if final23_ready else "ensemble(lr,cb,ebm)",
                    "classes": [0, 1],
                    "feature_count": 23 if final23_ready else 27,
                    "validated_for_ofphil_4tier": False,
                },
            ],
        }

    def _prepare_feature_dataframe(self, feat_dict: Dict[str, Any], use_23_schema: bool = False) -> pd.DataFrame:
        feature_cols = self._feature_schema.get("feature_cols") or self._feature_schema.get("feature_order", [])
        cat_cols = self._feature_schema.get("cat_cols", [])
        num_cols = self._feature_schema.get("num_cols", [])

        row = {}
        for c in num_cols:
            if use_23_schema:
                # Same parsing as training: "29,500" / "PHP 20,000" -> number; blank -> NaN (median-imputed by the preprocessor)
                row[c] = _parse_num(feat_dict.get(c))
                continue
            val = feat_dict.get(c, 0.0)
            try:
                row[c] = float(val) if val is not None else 0.0
            except (ValueError, TypeError):
                row[c] = 0.0

        for c in cat_cols:
            val = feat_dict.get(c, "MISSING" if use_23_schema else "UNKNOWN")
            row[c] = (
                self._normalize_cat_for_23(c, val)
                if use_23_schema
                else (str(val).strip().upper() if val is not None else "UNKNOWN")
            )

        df = pd.DataFrame([row])
        if feature_cols:
            df = df[feature_cols]
        return df

    def _explain_final23(self, candidate: str, X_prep: np.ndarray, feat_dict: Dict[str, Any]) -> List[FeatureContribution]:
        feature_cols = self._feature_schema.get("feature_cols") or self._feature_schema.get("feature_order", [])
        scores: Optional[List[float]] = None
        if candidate in ("ebm", "ensemble") and self._ebm23_model is not None:
            try:
                local_exp = self._ebm23_model.explain_local(X_prep)
                scores = [float(v) for v in (local_exp.data(0).get("scores") or [])]
            except Exception:
                scores = None
        if scores is None and self._cb23_model is not None:
            try:
                from catboost import Pool
                shap_vals = self._cb23_model.get_feature_importance(data=Pool(X_prep), type="ShapValues")[0][:-1]
                scores = [float(v) for v in shap_vals]
            except Exception:
                scores = None
        if not scores:
            return []
        paired = sorted(zip(feature_cols[:len(scores)], scores), key=lambda x: abs(x[1]), reverse=True)[:6]
        return [
            FeatureContribution(
                feature=fname,
                value=feat_dict.get(fname, "encoded"),
                contribution=round(float(val), 4),
            )
            for fname, val in paired
        ]

    def _append_history(self, entry: Dict[str, Any]) -> None:
        try:
            history: List[Dict[str, Any]] = []
            if ML_HISTORY_FILE.exists():
                history = json.loads(ML_HISTORY_FILE.read_text(encoding="utf-8"))
            history.insert(0, entry)
            ML_HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
            ML_HISTORY_FILE.write_text(json.dumps(history[:500], indent=2), encoding="utf-8")
        except Exception:
            pass

    def predict(self, payload: MLPredictRequest) -> MLPredictResponse:
        now = _utc_now()
        candidate = payload.model_candidate.strip().lower()

        # Check if gating is enforced and allow_experimental_binary is False
        if not payload.allow_experimental_binary:
            res = MLPredictResponse(
                prediction_enabled=False,
                status="AWAITING_4TIER_VALIDATION",
                model_candidate=candidate,
                model_version=f"{candidate}_phase05_v1",
                classes_supported=[0, 1],
                api_classification=payload.api_classification,
                disagrees_with_api=None,
                requires_msw_review=True,
                prediction_timestamp=now,
                provenance_note=(
                    "ML predictions are currently gated pending institutional sign-off. "
                    "Deterministic OFPHIL API classification remains authoritative."
                ),
            )
            self._append_history(res.model_dump())
            return res

        feat_dict = payload.features.model_dump()
        top_explanations: List[FeatureContribution] = []
        used_23_schema = False

        try:
            if candidate in ("catboost", "ebm", "ensemble") and self._ensure_final23_loaded():
                used_23_schema = True
                df23 = self._prepare_feature_dataframe(feat_dict, use_23_schema=True)
                X_prep = self._prep23.transform(df23)
                p_cb_raw = float(self._cb23_model.predict_proba(X_prep)[0, 1])
                p_ebm_raw = float(self._ebm23_model.predict_proba(X_prep)[0, 1])
                platt = self._platt23 or {}
                cal_cb = platt.get("CatBoost", platt.get("catboost"))  # v1 bundle uses "CatBoost", v2/v3 use "catboost"
                cal_ebm = platt.get("EBM", platt.get("ebm"))
                p_cb_cal = self._apply_platt(cal_cb, p_cb_raw)
                p_ebm_cal = self._apply_platt(cal_ebm, p_ebm_raw)

                weights = self._feature_schema.get("voting_weights") or self._feature_schema.get("weights") or {"CatBoost": 0.5, "EBM": 0.5}
                w_cb = float(weights.get("CatBoost", weights.get("catboost", 0.5)))
                w_ebm = float(weights.get("EBM", weights.get("ebm", 0.5)))
                w_sum = max(1e-6, w_cb + w_ebm)
                p_ens_cal = (w_cb * p_cb_cal + w_ebm * p_ebm_cal) / w_sum

                thr = float(self._feature_schema.get("threshold", 0.5))
                bundle_tag = "v3_503_grouped" if FINAL_23_DIR == FINAL_23_V3_DIR else "v1"
                if candidate == "catboost":
                    p_pos = p_cb_cal
                    version = f"catboost_23_predictors_{bundle_tag}"
                elif candidate == "ebm":
                    p_pos = p_ebm_cal
                    version = f"ebm_23_predictors_{bundle_tag}"
                else:
                    p_pos = p_ens_cal
                    version = f"soft_voting_ensemble_23_predictors_{bundle_tag}"

                prob_arr = np.array([1.0 - p_pos, p_pos], dtype=float)
                pred_class = int(p_pos >= thr)
                top_explanations = self._explain_final23(candidate, X_prep, feat_dict)
            else:
                df = self._prepare_feature_dataframe(feat_dict, use_23_schema=False)
                if candidate == "logistic_regression":
                    model = self._load_lr()
                    if model is None:
                        return self._unavailable_response(candidate, "logistic_regression_baseline.joblib not found (superseded by 23-predictor CatBoost + EBM).", now, payload)
                    prob_arr = model.predict_proba(df)[0]
                    pred_class = int(np.argmax(prob_arr))
                    try:
                        prep = model.named_steps["prep"]
                        clf = model.named_steps["clf"]
                        Xt = prep.transform(df)
                        feature_names = prep.get_feature_names_out()
                        coefs = clf.coef_[0]
                        Xt_vals = Xt.toarray()[0] if hasattr(Xt, "toarray") else np.array(Xt)[0]
                        impacts = Xt_vals * coefs
                        paired = sorted(zip(feature_names, impacts), key=lambda x: abs(x[1]), reverse=True)[:6]
                        for fname, score in paired:
                            clean_name = fname.replace("num__", "").replace("cat__", "")
                            top_explanations.append(FeatureContribution(
                                feature=clean_name,
                                value=feat_dict.get(clean_name, "encoded"),
                                contribution=round(float(score), 4),
                            ))
                    except Exception as e:
                        logger.warning(f"LR explanation generation failed: {e}")
                    version = "logistic_regression_phase05_v1"

                elif candidate == "catboost":
                    model = self._load_cb()
                    if model is None:
                        return self._unavailable_response(candidate, "catboost_model.joblib not found.", now, payload)
                    prob_arr = model.predict_proba(df)[0]
                    pred_class = int(np.argmax(prob_arr))
                    version = "catboost_phase05_v1"

                elif candidate == "ebm":
                    model = self._load_ebm()
                    if model is None:
                        return self._unavailable_response(candidate, "ebm_model.joblib not found.", now, payload)
                    prob_arr = model.predict_proba(df)[0]
                    pred_class = int(np.argmax(prob_arr))
                    version = "ebm_phase05_v1"

                elif candidate == "ensemble":
                    lr = self._load_lr()
                    cb = self._load_cb()
                    ebm = self._load_ebm()
                    if not (lr and cb and ebm):
                        return self._unavailable_response(candidate, "One or more ensemble models unavailable.", now, payload)
                    prob_arr = (lr.predict_proba(df)[0] + cb.predict_proba(df)[0] + ebm.predict_proba(df)[0]) / 3.0
                    pred_class = int(np.argmax(prob_arr))
                    version = "soft_voting_ensemble_phase05_v1"

                else:
                    return MLPredictResponse(
                        prediction_enabled=False,
                        status="UNSUPPORTED_MODEL_CANDIDATE",
                        model_candidate=candidate,
                        model_version="none",
                        classes_supported=[],
                        prediction_timestamp=now,
                        provenance_note=f"Unknown model candidate '{candidate}'. Approved models: logistic_regression, catboost, ebm, ensemble.",
                    )

        except Exception as e:
            logger.error(f"Inference error with model {candidate}: {e}")
            return self._unavailable_response(candidate, f"Inference execution failed: {e}", now, payload)

        probs = {
            "class_0_non_indigent": round(float(prob_arr[0]), 4),
            "class_1_indigent": round(float(prob_arr[1]), 4),
        }
        pred_label = "Charity Eligible (Binary Class 1)" if pred_class == 1 else "Non-Charity / Review (Binary Class 0)"

        disagrees = None
        if payload.api_classification:
            api_is_charity = payload.api_classification in {
                "INDIGENT",
                "FINANCIALLY_INCAPACITATED_B1",
                "FINANCIALLY_INCAPACITATED_B2",
            }
            disagrees = (pred_class == 1) != api_is_charity

        res = MLPredictResponse(
            prediction_enabled=True,
            status="EXPERIMENTAL_BINARY_PREDICTION",
            model_candidate=candidate,
            model_version=version,
            classes_supported=[0, 1],
            predicted_class=pred_class,
            predicted_label=pred_label,
            probabilities=probs,
            top_explanations=top_explanations,
            api_classification=payload.api_classification,
            disagrees_with_api=disagrees,
            requires_msw_review=True,
            prediction_timestamp=now,
            provenance_note=(
                f"Prediction from Pipeline 2 final 23-predictor {candidate} model (Platt-calibrated). "
                "AI provides decision support only; final charity classification authority rests with the MSW."
                if used_23_schema
                else f"Prediction from approved Phase 05 {candidate} model using 27 clinical features. "
                "AI provides decision support only; final charity classification authority rests with the MSW."
            ),
        )
        self._append_history({"assessment_id": payload.assessment_id, **res.model_dump()})
        return res

    def _unavailable_response(
        self, candidate: str, note: str, now: str, payload: MLPredictRequest
    ) -> MLPredictResponse:
        res = MLPredictResponse(
            prediction_enabled=False,
            status="MODEL_ASSET_UNAVAILABLE",
            model_candidate=candidate,
            model_version="unavailable",
            classes_supported=[],
            api_classification=payload.api_classification,
            requires_msw_review=True,
            prediction_timestamp=now,
            provenance_note=note,
        )
        self._append_history(res.model_dump())
        return res


ml_prediction_service = MLPredictionService()


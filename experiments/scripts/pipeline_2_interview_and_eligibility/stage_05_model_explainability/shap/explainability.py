"""
Pipeline 3 — Explainability Artifact Extraction (CatBoost, EBM, and SHAP).
Uses existing verified checkpoints without retraining.
If SHAP cannot be computed reliably, marks SHAP as NOT EVALUATED.
"""
import json
import joblib
import numpy as np
import pandas as pd
from common import PROJECT_ROOT, REPORT_DIR, get_logger, load_config, timed_stage

logger = get_logger("pipeline_3.explainability")


def extract_explainability() -> dict:
    cfg = load_config()
    auth = pd.read_csv(PROJECT_ROOT / cfg["data"]["authentic_patients_csv"])
    meta = json.loads((PROJECT_ROOT / cfg["data"]["split_and_schema_json"]).read_text(encoding="utf-8"))
    fcols = meta["feature_cols"]
    auth_test = auth.iloc[meta["auth_test_indices"]].copy()
    X_test = auth_test[fcols].copy()

    cb_pipe = joblib.load(PROJECT_ROOT / cfg["active_models"]["catboost"]["checkpoint"])
    ebm_pipe = joblib.load(PROJECT_ROOT / cfg["active_models"]["ebm"]["checkpoint"])

    out = {}

    # 1. CatBoost feature importance (aggregated back to original 27 feature names if OHE)
    with timed_stage(logger, "Extract CatBoost feature importance"):
        cb_prep = cb_pipe.named_steps["prep"]
        cb_clf = cb_pipe.named_steps["clf"]
        cb_imp = cb_clf.get_feature_importance()
        try:
            trans_names = list(cb_prep.get_feature_names_out())
        except Exception:
            trans_names = [f"f_{i}" for i in range(len(cb_imp))]
        cb_df = pd.DataFrame({"feature": trans_names, "importance": cb_imp}).sort_values("importance", ascending=False)
        cb_df.to_csv(REPORT_DIR / "catboost_feature_importance.csv", index=False)
        out["catboost_top10"] = cb_df.head(10).to_dict(orient="records")

    # 2. EBM global feature importance
    with timed_stage(logger, "Extract EBM global feature importance"):
        ebm_clf = ebm_pipe.named_steps["clf"]
        ebm_global = ebm_clf.explain_global()
        gdata = ebm_global.data()
        ebm_df = pd.DataFrame({"feature": gdata["names"], "importance": gdata["scores"]}).sort_values("importance", ascending=False)
        ebm_df.to_csv(REPORT_DIR / "ebm_global_feature_importance.csv", index=False)
        out["ebm_top10"] = ebm_df.head(10).to_dict(orient="records")

    # 3. SHAP on CatBoost (TreeExplainer on transformed authentic held-out test set)
    with timed_stage(logger, "Compute SHAP values for CatBoost"):
        try:
            import shap
            X_test_trans = cb_prep.transform(X_test)
            if hasattr(X_test_trans, "toarray"):
                X_test_trans = X_test_trans.toarray()
            explainer = shap.TreeExplainer(cb_clf)
            shap_vals = explainer.shap_values(X_test_trans)
            if isinstance(shap_vals, list):
                shap_vals = shap_vals[-1]
            np.save(REPORT_DIR / "catboost_test_shap_values.npy", np.asarray(shap_vals))
            np.save(REPORT_DIR / "catboost_test_transformed.npy", np.asarray(X_test_trans))
            (REPORT_DIR / "catboost_transformed_feature_names.json").write_text(json.dumps(trans_names, indent=2), encoding="utf-8")
            mean_abs = np.abs(shap_vals).mean(axis=0)
            shap_df = pd.DataFrame({"feature": trans_names, "mean_abs_shap": mean_abs}).sort_values("mean_abs_shap", ascending=False)
            shap_df.to_csv(REPORT_DIR / "catboost_shap_importance.csv", index=False)
            out["shap_status"] = "COMPUTED"
            out["shap_top10"] = shap_df.head(10).to_dict(orient="records")
        except Exception as exc:
            out["shap_status"] = "NOT EVALUATED"
            out["shap_reason"] = f"{type(exc).__name__}: {exc}"

    (REPORT_DIR / "explainability_summary.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    logger.info(f"Explainability complete. SHAP status: {out['shap_status']}")
    return out


if __name__ == "__main__":
    extract_explainability()

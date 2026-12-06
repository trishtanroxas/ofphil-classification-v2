"""
Read-Only Scientific Verification & Multimodal Dataset Reconciliation Script.
Does NOT train any models or modify any checkpoints, splits, or evaluation results.
"""
import json
import sys
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    roc_auc_score,
)

ROOT = Path(__file__).resolve().parents[3]


def ece(y_true, y_prob, n_bins=10):
    y_true = np.asarray(y_true, dtype=float)
    y_prob = np.clip(np.asarray(y_prob, dtype=float), 0.0, 1.0)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    val = 0.0
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        m = (y_prob >= lo) & (y_prob <= hi) if i == n_bins - 1 else (y_prob >= lo) & (y_prob < hi)
        if np.any(m):
            val += (np.sum(m) / len(y_true)) * abs(np.mean(y_true[m]) - np.mean(y_prob[m]))
    return float(val)


def main():
    print("=== 1. ELIGIBILITY DATASET RECONCILIATION ===")
    tab_dir = ROOT / "data" / "processed" / "tabular"
    for fname in [
        "ofphil_authentic_patients.csv",
        "ofphil_synthetic_augmentation.csv",
        "ofphil_synthetic_train_eligible_dedup.csv",
        "ofphil_unified_cleaned.csv",
    ]:
        p = tab_dir / fname
        if p.exists():
            df = pd.read_csv(p)
            id_cols = [c for c in df.columns if "id" in c.lower() or "source" in c.lower() or "origin" in c.lower() or "synthetic" in c.lower()]
            print(f"  {fname}: rows={len(df)}, cols={len(df.columns)}, id/origin cols={id_cols}")
            for c in id_cols[:4]:
                if df[c].nunique() <= 10:
                    print(f"    {c}: {df[c].value_counts(dropna=False).to_dict()}")
                else:
                    print(f"    {c}: {df[c].nunique()} unique (sample: {df[c].dropna().head(3).tolist()})")

    print("\n=== 2. SBERT-RF LOCKED EVAL RECOMPUTATION (n=108) ===")
    rf_csv = ROOT / "experiments" / "reports" / "pipeline_2" / "sbert_rf" / "locked_eval_108_model_comparison_predictions.csv"
    df_rf = pd.read_csv(rf_csv)
    y_rf = df_rf["y"].values
    yp_rf = df_rf["model_c_pred"].values
    ypr_rf = df_rf["model_c_prob"].values
    print(f"  n={len(df_rf)}, Acc={accuracy_score(y_rf, yp_rf)*100:.2f}%, BalAcc={balanced_accuracy_score(y_rf, yp_rf)*100:.2f}%, MacroF1={f1_score(y_rf, yp_rf, average='macro')*100:.2f}%")
    print(f"  ROC-AUC={roc_auc_score(y_rf, ypr_rf)*100:.2f}%, PR-AUC={average_precision_score(y_rf, ypr_rf)*100:.2f}%, Brier={brier_score_loss(y_rf, ypr_rf):.4f}, ECE={ece(y_rf, ypr_rf):.4f}")
    print(f"  Confusion Matrix [[TN,FP],[FN,TP]]: {confusion_matrix(y_rf, yp_rf).tolist()}")

    print("\n=== 3. MULTIMODAL CORRESPONDENCE AUDIT ===")
    int_pii = ROOT / "data" / "processed" / "pipeline_2_interview_llm" / "ofphil_interview_pii_masked.csv"
    if int_pii.exists():
        df_i = pd.read_csv(int_pii)
        print(f"  ofphil_interview_pii_masked.csv: rows={len(df_i)}, cols={list(df_i.columns)}")
        print(f"  sample anon_record_id: {df_i['anon_record_id'].head(5).tolist()}")
    auth_df = pd.read_csv(tab_dir / "ofphil_authentic_patients.csv")
    auth_id_cols = [c for c in auth_df.columns if "id" in c.lower() or "record" in c.lower() or "case" in c.lower()]
    print(f"  ofphil_authentic_patients.csv id cols: {auth_id_cols}")
    for c in auth_id_cols:
        print(f"    {c} sample: {auth_df[c].head(5).tolist()}")

    print("\n=== 4. ACTIVE CHECKPOINT CLASS ORDERING & FOLDSAFEPREPROCESSOR INSPECTION ===")
    from catboost import CatBoostClassifier
    cb = CatBoostClassifier()
    cb.load_model(str(ROOT / "models" / "pipeline_3_unified" / "catboost_unified.cbm"))
    ebm = joblib.load(ROOT / "models" / "pipeline_3_unified" / "ebm_unified.joblib")
    print(f"  CatBoost classes_: {list(cb.classes_)}, feature_names count={len(cb.feature_names_)}")
    print(f"  EBM classes_: {list(ebm.classes_)}, n_features_in_={ebm.n_features_in_}")

    import __main__
    class FoldSafePreprocessor:
        pass
    __main__.FoldSafePreprocessor = FoldSafePreprocessor
    prep = joblib.load(ROOT / "models" / "pipeline_3_unified" / "preprocessor_unified.joblib")
    print(f"  FoldSafePreprocessor encoder_ type: {type(prep.encoder_)}")
    print(f"  FoldSafePreprocessor num_cols ({len(prep.num_cols)}): {prep.num_cols}")
    print(f"  FoldSafePreprocessor cat_cols ({len(prep.cat_cols)}): {len(prep.cat_cols)} cols")

    print("\n=== 5. OOF 10-FOLD ELIGIBILITY RECOMPUTATION (n=119) ===")
    oof = pd.read_csv(ROOT / "experiments" / "reports" / "two_pipeline_fusion" / "oof_10fold_eligibility_predictions.csv")
    y_el = oof["y_true"].values
    for name, col in [("CatBoost", "catboost_prob"), ("EBM", "ebm_prob"), ("50/50 Soft Voting", "ensemble_prob")]:
        p = oof[col].values
        yp = (p >= 0.5).astype(int)
        print(
            f"  {name:18s}: Acc={accuracy_score(y_el, yp)*100:.2f}%, MacroF1={f1_score(y_el, yp, average='macro')*100:.2f}%, "
            f"ROC-AUC={roc_auc_score(y_el, p)*100:.2f}%, PR-AUC={average_precision_score(y_el, p)*100:.2f}%, "
            f"Brier={brier_score_loss(y_el, p):.4f}, ECE={ece(y_el, p):.4f}, CM={confusion_matrix(y_el, yp).tolist()}"
        )
    # Check if ensemble accuracy improves at dev-selected threshold 0.49 or optimal threshold
    p_ens = oof["ensemble_prob"].values
    print(f"  50/50 Soft Voting @ thr=0.49: Acc={accuracy_score(y_el, (p_ens >= 0.49).astype(int))*100:.2f}%")


if __name__ == "__main__":
    main()

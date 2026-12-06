"""
Pipeline 3 — Modular Data Preparation & Containment Verification.
Preserves all original datasets untouched.
"""
import json
import pandas as pd
from common import (
    PROJECT_ROOT,
    REPORT_DIR,
    get_logger,
    load_config,
    timed_stage,
    validate_feature_schema,
    verify_group_containment,
)

logger = get_logger("pipeline_3.data_preparation")


def prepare_and_verify() -> dict:
    cfg = load_config()
    auth_path = PROJECT_ROOT / cfg["data"]["authentic_patients_csv"]
    syn_path = PROJECT_ROOT / cfg["data"]["synthetic_augmentation_csv"]
    dedup_path = PROJECT_ROOT / cfg["data"]["synthetic_train_eligible_dedup_csv"]
    split_path = PROJECT_ROOT / cfg["data"]["split_and_schema_json"]

    with timed_stage(logger, "Load datasets & validate schema"):
        auth = pd.read_csv(auth_path)
        syn = pd.read_csv(syn_path)
        meta = json.loads(split_path.read_text(encoding="utf-8"))
        feature_cols = meta["feature_cols"]
        validate_feature_schema(auth, feature_cols, "Authentic")
        validate_feature_schema(syn, feature_cols, "Synthetic")

    auth_train = auth.iloc[meta["auth_train_indices"]].copy()
    auth_test = auth.iloc[meta["auth_test_indices"]].copy()
    syn_raw = syn.iloc[meta["syn_train_indices"]].copy()

    dup_mask = syn_raw.duplicated(keep="first")
    syn_dedup = syn_raw[~dup_mask].copy()
    dedup_path.parent.mkdir(parents=True, exist_ok=True)
    syn_dedup.to_csv(dedup_path, index=False)

    containment = verify_group_containment(auth_train, auth_test, syn_dedup, meta["cv_folds"])
    if not containment["strict_containment_verified"]:
        raise RuntimeError("Patient-group containment verification FAILED!")

    logger.info(
        f"Verified: auth_train={len(auth_train)}, syn_dedup={len(syn_dedup)} "
        f"(removed {int(dup_mask.sum())} exact dups), auth_test={len(auth_test)}"
    )
    return containment


if __name__ == "__main__":
    prepare_and_verify()

"""Audit SBERT datasets for exact-text, template-family, and case-ID cross-split leakage."""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path
import pandas as pd

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
DATA_DIR = ROOT / "data/processed/pipeline_2_sbert"
REP_DIR = ROOT / "experiments/reports/pipeline_2/sbert"
REP_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    df = pd.read_csv(DATA_DIR / "task_a_relevance.csv", dtype=str).fillna("")
    tpl_sp, case_sp, sha_sp = defaultdict(set), defaultdict(set), defaultdict(set)
    for _, r in df.iterrows():
        sp = r["split"]
        tpl_sp[r["template_family_id"]].add(sp)
        case_sp[r["test_case_id"]].add(sp)
        h = hashlib.sha256((r["question"] + "\n" + r["response"]).strip().lower().encode("utf-8")).hexdigest()
        sha_sp[h].add(sp)

    audit = {
        "total_rows": len(df),
        "unique_template_families": len(tpl_sp),
        "cross_split_template_family_leakage": sum(1 for v in tpl_sp.values() if len(v) > 1),
        "cross_split_case_id_leakage": sum(1 for v in case_sp.values() if len(v) > 1),
        "cross_split_exact_qa_leakage": sum(1 for v in sha_sp.values() if len(v) > 1),
        "status": "PASS" if sum(1 for v in tpl_sp.values() if len(v) > 1) == 0 else "FAIL",
    }
    (REP_DIR / "sbert_leakage_audit_report.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()

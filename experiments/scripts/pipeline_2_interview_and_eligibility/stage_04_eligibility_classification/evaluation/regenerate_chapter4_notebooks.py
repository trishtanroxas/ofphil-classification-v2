"""
Regenerate, execute, and export HTML for Chapter 4 notebooks:
  - experiments/notebooks/chapter4/SOP1_dataset_distribution.ipynb
  - experiments/notebooks/chapter4/SOP3_classification_models.ipynb
  - experiments/notebooks/chapter4/SOP4_model_performance_evaluation.ipynb

All Track A / Track B comparisons and Logistic Regression references are removed;
all results are loaded live from the unified Pipeline 3 artifacts in reports/pipeline_3_unified/.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[3]
NB_DIR = ROOT / "experiments" / "notebooks" / "chapter4"
HTML_DIR = ROOT / "reports" / "pipeline_3_unified" / "html"


def _make_nb(cells: list) -> nbf.NotebookNode:
    nb = nbf.v4.new_notebook()
    nb["cells"] = cells
    nb["metadata"]["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    return nb


def build_sop1() -> nbf.NotebookNode:
    return _make_nb(
        [
            nbf.v4.new_markdown_cell(
                "# SOP 1 — Unified Dataset Distribution, Cleaning & Patient-Level Leakage Audit\n\n"
                "This notebook documents the **single unified patient eligibility dataset** combining authentic and synthetic records "
                "from `data/raw/tabular/samples/charity-patient.csv`. Separate Track A and Track B experimental tracks have been removed.\n\n"
                "> **Note:** The main evaluation uses a combined authentic and synthetic dataset and does not represent exclusively real-patient performance."
            ),
            nbf.v4.new_code_cell(
                "import json\n"
                "from pathlib import Path\n"
                "import pandas as pd\n"
                "from IPython.display import Image, display\n\n"
                "ROOT = Path.cwd()\n"
                "while not (ROOT / 'reports' / 'pipeline_3_unified').exists() and ROOT.parent != ROOT:\n"
                "    ROOT = ROOT.parent\n"
                "RDIR = ROOT / 'reports' / 'pipeline_3_unified'\n\n"
                "recon = pd.read_csv(RDIR / 'dataset_reconciliation.csv')\n"
                "display(recon)"
            ),
            nbf.v4.new_code_cell(
                "splits = json.loads((RDIR / 'patient_level_split_manifests.json').read_text(encoding='utf-8'))\n"
                "audit = json.loads((RDIR / 'data_leakage_audit.json').read_text(encoding='utf-8'))\n"
                "print('=== Final Split Summary ===')\n"
                "for k in ['final_cleaned_size', 'unique_patient_groups', 'eligible_count', 'ineligible_count', 'authentic_count', 'synthetic_count', 'development_size', 'held_out_test_size']:\n"
                "    print(f'{k}: {splits[k]}')\n"
                "print('\\n=== Patient-Level Leakage Audit ===')\n"
                "print(json.dumps(audit, indent=2))\n"
                "display(pd.DataFrame(splits['fold_manifests']))"
            ),
            nbf.v4.new_code_cell(
                "display(Image(filename=str(RDIR / 'figures' / 'fig01_unified_dataset_distribution.png')))"
            ),
        ]
    )


def build_sop3() -> nbf.NotebookNode:
    return _make_nb(
        [
            nbf.v4.new_markdown_cell(
                "# SOP 3 — Unified Classification Models & Explainability\n\n"
                "Active Pipeline 3 models trained from fresh initialization on identical patient-level partitions:\n"
                "1. **CatBoost** (50% ensemble weight)\n"
                "2. **Explainable Boosting Machine (EBM)** (50% ensemble weight)\n"
                "3. **Equal-Weight Soft-Voting Ensemble** (50% CatBoost + 50% EBM)\n\n"
                "Logistic Regression and separate Track A / Track B configurations are excluded."
            ),
            nbf.v4.new_code_cell(
                "import json\n"
                "from pathlib import Path\n"
                "import pandas as pd\n"
                "from IPython.display import Image, display\n\n"
                "ROOT = Path.cwd()\n"
                "while not (ROOT / 'models' / 'pipeline_3_unified').exists() and ROOT.parent != ROOT:\n"
                "    ROOT = ROOT.parent\n"
                "cfg = json.loads((ROOT / 'models' / 'pipeline_3_unified' / 'ensemble_config.json').read_text(encoding='utf-8'))\n"
                "print(json.dumps(cfg, indent=2))"
            ),
            nbf.v4.new_code_cell(
                "RDIR = ROOT / 'reports' / 'pipeline_3_unified'\n"
                "print('Top 10 CatBoost SHAP Features:')\n"
                "display(pd.read_csv(RDIR / 'shap_feature_importance.csv').head(10))\n"
                "print('Top 10 EBM Global Terms:')\n"
                "display(pd.read_csv(RDIR / 'ebm_feature_importance.csv').head(10))\n"
                "display(Image(filename=str(RDIR / 'figures' / 'fig05_shap_and_ebm_importance.png')))"
            ),
        ]
    )


def build_sop4() -> nbf.NotebookNode:
    return _make_nb(
        [
            nbf.v4.new_markdown_cell(
                "# SOP 4 — Unified Model Performance Evaluation\n\n"
                "Evaluates CatBoost, EBM, and the 50/50 Soft-Voting Ensemble on the unified dataset using "
                "10-fold patient-level StratifiedGroupKFold CV, pooled OOF, held-out test set, and a supplementary "
                "authentic-only generalization breakdown.\n\n"
                "> **Disclaimer:** The main evaluation uses a combined authentic and synthetic dataset and does not represent exclusively real-patient performance."
            ),
            nbf.v4.new_code_cell(
                "import json\n"
                "from pathlib import Path\n"
                "import pandas as pd\n"
                "from IPython.display import Image, display\n\n"
                "ROOT = Path.cwd()\n"
                "while not (ROOT / 'reports' / 'pipeline_3_unified').exists() and ROOT.parent != ROOT:\n"
                "    ROOT = ROOT.parent\n"
                "RDIR = ROOT / 'reports' / 'pipeline_3_unified'\n\n"
                "summary_df = pd.read_csv(RDIR / 'model_comparison_summary.csv')\n"
                "display(summary_df)"
            ),
            nbf.v4.new_code_cell(
                "res = json.loads((RDIR / 'unified_evaluation_results.json').read_text(encoding='utf-8'))\n"
                "print('=== Held-Out Test Metrics (Combined Authentic + Synthetic) ===')\n"
                "print(json.dumps(res['held_out_test_metrics'], indent=2))\n"
                "print('\\n=== Supplementary Authentic-Only Held-Out Test Breakdown ===')\n"
                "print(json.dumps(res['supplementary_authentic_only_test'], indent=2))"
            ),
            nbf.v4.new_code_cell(
                "for fig_name in ['fig02_confusion_matrices_test.png', 'fig03_roc_curves_test.png', 'fig04_calibration_curves_test.png']:\n"
                "    display(Image(filename=str(RDIR / 'figures' / fig_name)))"
            ),
        ]
    )


def main() -> None:
    NB_DIR.mkdir(parents=True, exist_ok=True)
    HTML_DIR.mkdir(parents=True, exist_ok=True)

    notebooks = {
        "SOP1_dataset_distribution.ipynb": build_sop1(),
        "SOP3_classification_models.ipynb": build_sop3(),
        "SOP4_model_performance_evaluation.ipynb": build_sop4(),
    }

    for fname, nb in notebooks.items():
        nb_path = NB_DIR / fname
        with open(nb_path, "w", encoding="utf-8") as f:
            nbf.write(nb, f)

        # Execute in-place
        subprocess.run(
            [
                sys.executable,
                "-m",
                "jupyter",
                "nbconvert",
                "--to",
                "notebook",
                "--execute",
                "--inplace",
                str(nb_path),
            ],
            check=True,
        )
        # Export HTML report
        subprocess.run(
            [
                sys.executable,
                "-m",
                "jupyter",
                "nbconvert",
                "--to",
                "html",
                "--output-dir",
                str(HTML_DIR),
                str(nb_path),
            ],
            check=True,
        )
        print(f"Executed and exported HTML: {fname}")


if __name__ == "__main__":
    main()

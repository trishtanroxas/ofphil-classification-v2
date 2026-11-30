"""Pipeline 1 — Stage 4 Unified Evaluation Entrypoint (4A & 4B)."""
from __future__ import annotations
import json
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir() and (p / "models").is_dir())
def main() -> None:
    p4a = ROOT / "experiments/checkpoints/pipeline_1/stage4a_efficientnetv2s_id/best_model.pth"
    p4b = ROOT / "experiments/checkpoints/pipeline_1/stage4b_efficientnetv2s_documents/best_model.pth"
    print(json.dumps({
        "stage4a_checkpoint_exists": p4a.exists(),
        "stage4b_checkpoint_exists": p4b.exists(),
        "note": "Run train_efficientnetv2s_id.py and train_efficientnetv2s_documents.py after readiness approval to generate checkpoints."
    }, indent=2))
if __name__ == "__main__":
    main()

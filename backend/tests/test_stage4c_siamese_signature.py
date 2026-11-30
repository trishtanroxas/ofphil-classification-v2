"""Unit & Synthetic Tensor Smoke Tests for Stage 4C Siamese Signature Verification."""
import importlib.util
import sys
from pathlib import Path
import pytest
import torch

ROOT = Path(__file__).resolve().parents[2]


def _load(rel_path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, str(ROOT / rel_path))
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


s_mod = _load("experiments/scripts/pipeline_1_document_processing/signature_verification/siamese_model.py", "siamese_model")
e_mod = _load("experiments/scripts/pipeline_1_document_processing/signature_verification/evaluate_siamese.py", "evaluate_siamese")


def test_shared_encoder_weights_and_embedding_shape():
    model = s_mod.SiameseResNet18(pretrained=False, embedding_dim=128)
    model.eval()
    x = torch.randn(2, 1, 224, 224)
    e1, e2, dist = model(x, x)
    assert e1.shape == (2, 128) and e2.shape == (2, 128)
    assert dist.shape == (2,)
    assert torch.allclose(e1, e2, atol=1e-6)  # Shared encoder weights guarantee identical embeddings


def test_contrastive_loss_behavior():
    crit = s_mod.ContrastiveLoss(margin=1.0)
    loss_good = crit(torch.tensor([0.05, 1.5]), torch.tensor([1, 0]))
    loss_bad = crit(torch.tensor([1.5, 0.05]), torch.tensor([1, 0]))
    assert float(loss_good) < float(loss_bad)


def test_pair_validation_unverified_rejection_and_signer_disjoint_guard():
    with pytest.raises(ValueError):
        s_mod.validate_pair_records([{
            "pair_type": "genuine_same_signer",
            "verification_status": "IDENTITY_UNVERIFIED",
            "signer_id_a": "S1", "signer_id_b": "S1",
        }])
    with pytest.raises(ValueError):
        s_mod.verify_signer_disjoint_splits({"S1", "S2"}, {"S2", "S3"}, {"S4"})


def test_checkpoint_save_reload_and_evaluation_metrics(tmp_path: Path):
    model = s_mod.SiameseResNet18(pretrained=False, embedding_dim=128)
    ckpt = tmp_path / "siamese_test.pth"
    torch.save(model.state_dict(), ckpt)
    sha = s_mod.checkpoint_sha256(ckpt)
    assert len(sha) == 64

    model2 = s_mod.SiameseResNet18(pretrained=False, embedding_dim=128)
    model2.load_state_dict(torch.load(ckpt, map_location="cpu", weights_only=True))
    model.eval(); model2.eval()
    x = torch.randn(1, 1, 224, 224)
    assert torch.allclose(model.forward_once(x), model2.forward_once(x), atol=1e-6)

    m = e_mod.compute_verification_metrics([0.1, 0.2, 1.2, 1.5], [1, 1, 0, 0])
    assert m["eer"] == 0.0 and m["roc_auc"] == 1.0 and m["verification_accuracy"] == 1.0

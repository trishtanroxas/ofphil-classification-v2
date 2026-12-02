"""
Pipeline 1 — Stage 4C: Siamese CNN Signature Verification (ResNet-18, 1-ch Grayscale, 128-d).
Includes:
  - Shared-weight SiameseResNet18 encoder + Euclidean distance
  - ContrastiveLoss
  - Grayscale 224x224 preprocessing (conservative train aug; deterministic val/test)
  - Strict pair validation & signer-disjoint split guard (rejects unverified identities)
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision.models as models
import torchvision.transforms as transforms
from PIL import Image, ImageOps
from torch.utils.data import Dataset

ALLOWED_PAIR_TYPES = {
    "genuine_same_signer",
    "genuine_different_signer",
    "verified_genuine_forgery",
    "verified_skilled_forgery",
}


class SiameseResNet18(nn.Module):
    """Siamese CNN with a single shared ResNet-18 encoder producing 128-d embeddings."""

    def __init__(self, pretrained: bool = True, embedding_dim: int = 128):
        super().__init__()
        weights = models.ResNet18_Weights.DEFAULT if pretrained else None
        backbone = models.resnet18(weights=weights)
        # Adapt first conv from 3-channel RGB to 1-channel grayscale (preserving ImageNet init mean)
        old_conv = backbone.conv1
        new_conv = nn.Conv2d(1, old_conv.out_channels, kernel_size=7, stride=2, padding=3, bias=False)
        if pretrained:
            with torch.no_grad():
                new_conv.weight.copy_(old_conv.weight.mean(dim=1, keepdim=True))
        backbone.conv1 = new_conv
        in_features = backbone.fc.in_features
        backbone.fc = nn.Identity()

        self.encoder = backbone
        self.embedding_head = nn.Sequential(
            nn.Linear(in_features, 256),
            nn.ReLU(inplace=True),
            nn.Dropout(0.2),
            nn.Linear(256, embedding_dim),
        )

    def forward_once(self, x: torch.Tensor) -> torch.Tensor:
        feat = self.encoder(x)
        return self.embedding_head(feat)

    def forward(self, x1: torch.Tensor, x2: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        e1 = self.forward_once(x1)
        e2 = self.forward_once(x2)
        dist = F.pairwise_distance(e1, e2, p=2, eps=1e-6)
        return e1, e2, dist


class ContrastiveLoss(nn.Module):
    """Standard Contrastive Loss (label=1 for genuine same-signer, label=0 for dissimilar/forgery)."""

    def __init__(self, margin: float = 1.0):
        super().__init__()
        self.margin = float(margin)

    def forward(self, distance: torch.Tensor, label: torch.Tensor) -> torch.Tensor:
        y = label.float()
        pos_loss = y * torch.pow(distance, 2)
        neg_loss = (1.0 - y) * torch.pow(torch.clamp(self.margin - distance, min=0.0), 2)
        return 0.5 * torch.mean(pos_loss + neg_loss)


def build_signature_transforms(train: bool = False) -> transforms.Compose:
    if train:
        return transforms.Compose([
            transforms.Grayscale(num_output_channels=1),
            transforms.Resize((224, 224)),
            transforms.RandomAffine(degrees=5, translate=(0.03, 0.03), scale=(0.95, 1.05), fill=255),
            transforms.ColorJitter(brightness=0.1, contrast=0.1),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.5], std=[0.5]),
        ])
    return transforms.Compose([
        transforms.Grayscale(num_output_channels=1),
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.5], std=[0.5]),
    ])


def validate_pair_records(pairs: List[Dict[str, Any]]) -> None:
    """Strictly reject unverified signatory identities, invalid pair types, or missing provenance."""
    for idx, p in enumerate(pairs):
        if p.get("pair_type") not in ALLOWED_PAIR_TYPES:
            raise ValueError(f"Pair {idx}: invalid pair_type '{p.get('pair_type')}'.")
        if p.get("verification_status") != "VERIFIED_SIGNATORY_REFERENCE":
            raise ValueError(f"Pair {idx}: unverified signatory reference rejected ('{p.get('verification_status')}').")
        if not str(p.get("signer_id_a", "")).strip() or not str(p.get("signer_id_b", "")).strip():
            raise ValueError(f"Pair {idx}: missing explicit signer identity.")
        if p["pair_type"] == "genuine_same_signer" and p["signer_id_a"] != p["signer_id_b"]:
            raise ValueError(f"Pair {idx}: genuine_same_signer cannot link different signers.")


def verify_signer_disjoint_splits(train_signers: Set[str], val_signers: Set[str], test_signers: Set[str]) -> None:
    overlap = (train_signers & val_signers) | (train_signers & test_signers) | (val_signers & test_signers)
    if overlap:
        raise ValueError(f"Signer identity leakage detected across splits: {sorted(overlap)}")


def checkpoint_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class SignaturePairDataset(Dataset):
    def __init__(self, pairs: List[Dict[str, Any]], transform=None):
        validate_pair_records(pairs)
        self.pairs = pairs
        self.transform = transform or build_signature_transforms(train=False)

    def __len__(self) -> int:
        return len(self.pairs)

    def __getitem__(self, idx: int):
        p = self.pairs[idx]
        with Image.open(p["path_a"]) as ia, Image.open(p["path_b"]) as ib:
            x1 = self.transform(ImageOps.exif_transpose(ia).convert("L"))
            x2 = self.transform(ImageOps.exif_transpose(ib).convert("L"))
        y = 1 if p["pair_type"] == "genuine_same_signer" else 0
        return x1, x2, torch.tensor(y, dtype=torch.long)

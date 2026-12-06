"""Shared Sentence-BERT encoder wrapper for OFPHIL Pipeline 2 (English, Filipino, Taglish)."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import torch


class SBERTInterviewEncoder:
    def __init__(self, model_name_or_path: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", device: str = "auto"):
        from sentence_transformers import SentenceTransformer

        if device == "auto":
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device
        self.model_name = model_name_or_path
        self.model = SentenceTransformer(model_name_or_path, device=self.device)

    def encode(self, texts: List[str], batch_size: int = 16, normalize: bool = True) -> np.ndarray:
        return self.model.encode(
            texts,
            batch_size=batch_size,
            convert_to_numpy=True,
            normalize_embeddings=normalize,
            show_progress_bar=False,
        )

    @staticmethod
    def cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
        a = np.asarray(vec_a, dtype=np.float32)
        b = np.asarray(vec_b, dtype=np.float32)
        denom = float(np.linalg.norm(a) * np.linalg.norm(b))
        return float(np.dot(a, b) / denom) if denom > 1e-12 else 0.0

    def classify_by_prototypes(self, text: str, prototypes: Dict[str, List[str]]) -> Tuple[str, float, Dict[str, float]]:
        q_emb = self.encode([text])[0]
        scores: Dict[str, float] = {}
        for label, phrases in prototypes.items():
            p_embs = self.encode(phrases)
            scores[label] = float(np.max(p_embs @ q_emb))
        best_label = max(scores, key=scores.get)
        return best_label, scores[best_label], scores

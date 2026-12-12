"""
Centralized Production Inference Service for Pipeline 2:
SBERT (paraphrase-multilingual-MiniLM-L12-v2 v3) + Random Forest Classifier (v1.0.0).

Features:
- Singleton lazy model loading (loads checkpoints once per process, never per request).
- Exact feature-extraction parity with training pipeline.
- Feature schema verification and input validation.
- Graceful degradation if checkpoints are missing or fail to load (never fabricates predictions).
- Prediction uncertainty flagging near the decision boundary.
- Semantic similarity helper for pre/post interview & MSW observation comparison.
"""
from __future__ import annotations

import logging
import re
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd

logger = logging.getLogger("SbertRfClassifierService")

PROJECT_ROOT = Path(__file__).resolve().parents[3]
_ST1 = PROJECT_ROOT / "models" / "pipeline_2" / "stage_01_interview_semantic_analysis"
# V5 = trained on interview-qna-dataset-final-2040.csv (deployed); V4 and legacy V1 remain as fallbacks.
V5_RF_CKPT = _ST1 / "rf_v5_2040" / "interview_rf_v5_2040.joblib"
V5_SBERT_CKPT = _ST1 / "sbert_v5_2040"
V4_RF_CKPT = PROJECT_ROOT / "models" / "pipeline_2" / "stage_01_interview_semantic_analysis" / "rf_v4_contrastive" / "interview_rf_v4_contrastive.joblib"
V4_SBERT_CKPT = PROJECT_ROOT / "models" / "pipeline_2" / "stage_01_interview_semantic_analysis" / "sbert_v4_contrastive"
LEGACY_RF_CKPT = PROJECT_ROOT / "experiments" / "checkpoints" / "pipeline_2" / "sbert_rf_v1" / "sbert_rf_classifier.joblib"
LEGACY_SBERT_CKPT = PROJECT_ROOT / "experiments" / "checkpoints" / "pipeline_2" / "sbert_multilingual_minilm_v3" / "best_model"

if V5_RF_CKPT.exists() and V5_SBERT_CKPT.exists():
    DEFAULT_RF_CKPT, DEFAULT_SBERT_CKPT = V5_RF_CKPT, V5_SBERT_CKPT
elif V4_RF_CKPT.exists() and V4_SBERT_CKPT.exists():
    DEFAULT_RF_CKPT, DEFAULT_SBERT_CKPT = V4_RF_CKPT, V4_SBERT_CKPT
else:
    DEFAULT_RF_CKPT, DEFAULT_SBERT_CKPT = LEGACY_RF_CKPT, LEGACY_SBERT_CKPT

CURRENCY_RE = re.compile(r"(php|peso|pesos|₱|\b\d{3,6}\b|kita|sahod|sweldo|income|salary|budget|gastos|bayad|expense)", re.I)
HOUSEHOLD_RE = re.compile(r"(pamilya|family|anak|children|asawa|spouse|kasama|members|katao|dependents|magulang|parents|bahay|house|room|rent|upa)", re.I)
MEDICAL_RE = re.compile(r"(mata|eye|cataract|katarata|glaucoma|surgery|opera|operasyon|gamot|medicine|doctor|doktor|ospital|hospital|checkup|malabo|blurry|vision|sakit|pain|philhealth)", re.I)
EMPLOYMENT_RE = re.compile(r"(trabaho|work|job|employed|unemployed|vendor|driver|laborer|tindera|magsasaka|wala|retire|senior|student|negosyo|business|raket|sideline)", re.I)
LOCATION_RE = re.compile(r"(barangay|brgy|city|lungsod|manila|quezon|caloocan|pasay|cavite|bulacan|laguna|rizal|province|probinsya|address|tira|nakatira|street|st\.)", re.I)
EVASIVE_SET = {"wala", "ewan", "hindi alam", "di ko alam", "ok", "okay", "n/a", "none", "idk", "secret", "ayoko"}


def _normalize_text(text: str) -> str:
    return " ".join(str(text or "").strip().lower().split())


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-zA-Z0-9\u00C0-\u024F]+", str(text or "").lower())


def _extract_single_structured_features(question: str, response: str) -> Dict[str, float]:
    q = str(question or "").strip()
    r = str(response or "").strip()
    q_toks = _tokenize(q)
    r_toks = _tokenize(r)
    q_set, r_set = set(q_toks), set(r_toks)
    union = q_set | r_set
    inter = q_set & r_set

    r_words = len(r_toks)
    q_words = max(len(q_toks), 1)
    r_chars = len(r)
    avg_word_len = float(np.mean([len(w) for w in r_toks])) if r_toks else 0.0
    sent_count = max(1, len([s for s in re.split(r"[.!?]+", r) if s.strip()])) if r else 0

    r_norm = _normalize_text(r)
    has_num = int(bool(re.search(r"\d+", r)))
    has_curr = int(bool(CURRENCY_RE.search(r)))
    has_hh = int(bool(HOUSEHOLD_RE.search(r)))
    has_med = int(bool(MEDICAL_RE.search(r)))
    has_emp = int(bool(EMPLOYMENT_RE.search(r)))
    has_loc = int(bool(LOCATION_RE.search(r)))

    q_curr = int(bool(CURRENCY_RE.search(q)))
    q_hh = int(bool(HOUSEHOLD_RE.search(q)))
    q_med = int(bool(MEDICAL_RE.search(q)))
    q_emp = int(bool(EMPLOYMENT_RE.search(q)))
    q_loc = int(bool(LOCATION_RE.search(q)))

    domain_match = int(
        (q_curr and has_curr)
        or (q_hh and has_hh)
        or (q_med and has_med)
        or (q_emp and has_emp)
        or (q_loc and has_loc)
    )
    domain_any_resp = int(has_curr or has_hh or has_med or has_emp or has_loc)

    return {
        "resp_word_count": float(r_words),
        "resp_char_count": float(r_chars),
        "resp_avg_word_len": avg_word_len,
        "resp_sentence_count": float(sent_count),
        "q_word_count": float(q_words),
        "length_ratio": float(r_words / q_words),
        "lexical_jaccard": float(len(inter) / len(union)) if union else 0.0,
        "lexical_overlap_q": float(len(inter) / len(q_set)) if q_set else 0.0,
        "has_number": float(has_num),
        "has_currency_cue": float(has_curr),
        "has_household_cue": float(has_hh),
        "has_medical_cue": float(has_med),
        "has_employment_cue": float(has_emp),
        "has_location_cue": float(has_loc),
        "domain_alignment": float(domain_match),
        "domain_any_resp": float(domain_any_resp),
        "is_empty": float(int(r_words == 0)),
        "is_evasive": float(int(r_norm in EVASIVE_SET)),
    }


class SbertRfClassifierService:
    """Singleton service managing SBERT v3 and Random Forest v1.0.0 inference."""

    def __init__(
        self,
        rf_checkpoint: Path = DEFAULT_RF_CKPT,
        sbert_checkpoint: Path = DEFAULT_SBERT_CKPT,
    ):
        self.rf_checkpoint = Path(rf_checkpoint)
        self.sbert_checkpoint = Path(sbert_checkpoint)
        self._lock = threading.Lock()
        self._loaded = False
        self._load_error: Optional[str] = None
        self._bundle: Optional[Dict[str, Any]] = None
        self._sbert: Any = None

    def _ensure_loaded(self) -> bool:
        if self._loaded:
            return self._bundle is not None and self._sbert is not None
        with self._lock:
            if self._loaded:
                return self._bundle is not None and self._sbert is not None
            try:
                if not self.rf_checkpoint.exists():
                    raise FileNotFoundError(f"RF checkpoint not found: {self.rf_checkpoint}")
                if not self.sbert_checkpoint.exists():
                    raise FileNotFoundError(f"SBERT checkpoint not found: {self.sbert_checkpoint}")

                from sentence_transformers import SentenceTransformer

                self._bundle = joblib.load(self.rf_checkpoint)
                self._sbert = SentenceTransformer(str(self.sbert_checkpoint), device="cpu")
                self._load_error = None
                logger.info(
                    "Loaded Pipeline 2 models: SBERT=%s, RF=%s",
                    self.sbert_checkpoint.name,
                    self._resolved_bundle_version(),
                )
            except Exception as exc:
                self._bundle = None
                self._sbert = None
                self._load_error = str(exc)
                logger.warning("Pipeline 2 SBERT-RF model unavailable: %s", exc)
            finally:
                self._loaded = True
            return self._bundle is not None and self._sbert is not None

    def _resolved_bundle_version(self) -> str:
        if not self._bundle:
            return "UNAVAILABLE"
        if "model_version" in self._bundle:
            return str(self._bundle["model_version"])
        if "rf_model" in self._bundle:
            if self.sbert_checkpoint.name == "sbert_v5_2040":
                return "sbert_v5_2040+rf_v5_2040"
            return "sbert_v4_contrastive+rf_v4"
        return "sbert_rf_v1.0.0"

    @property
    def is_available(self) -> bool:
        return self._ensure_loaded()

    @property
    def model_version(self) -> str:
        if self._ensure_loaded() and self._bundle:
            return self._resolved_bundle_version()
        return "UNAVAILABLE"

    @property
    def load_error(self) -> Optional[str]:
        return self._load_error

    def compute_semantic_similarity(self, text_a: str, text_b: str) -> Optional[float]:
        """Compute SBERT cosine similarity between two texts (e.g., pre/post or response/observation)."""
        a = str(text_a or "").strip()
        b = str(text_b or "").strip()
        if not a or not b or not self._ensure_loaded():
            return None
        try:
            embs = self._sbert.encode([a, b], normalize_embeddings=True, show_progress_bar=False)
            sim = float(np.dot(embs[0], embs[1]))
            return round(sim, 4)
        except Exception as exc:
            logger.warning("Semantic similarity computation failed: %s", exc)
            return None

    def classify_qa_pair(self, question: str, response: str) -> Dict[str, Any]:
        """
        Classify a single (question, response) pair using SBERT v3 + Random Forest v1.0.0.
        Returns structured output keeping ML predictions distinct from rubric scores.
        """
        q = str(question or "").strip()
        r = str(response or "").strip()

        if not r:
            return {
                "status": "NOT_EVALUATED",
                "predicted_class": None,
                "display_label": "No Response Provided",
                "relevance_probability": None,
                "sbert_cosine_similarity": None,
                "uncertainty_flag": False,
                "model_version": self.model_version,
            }

        if not self._ensure_loaded() or self._bundle is None:
            return {
                "status": "MODEL_UNAVAILABLE",
                "predicted_class": None,
                "display_label": "Semantic Classifier Unavailable",
                "relevance_probability": None,
                "sbert_cosine_similarity": None,
                "uncertainty_flag": True,
                "model_version": "UNAVAILABLE",
                "error": self._load_error,
            }

        try:
            q_emb = np.asarray(
                self._sbert.encode([q], normalize_embeddings=True, show_progress_bar=False),
                dtype=np.float32,
            )
            r_emb = np.asarray(
                self._sbert.encode([r], normalize_embeddings=True, show_progress_bar=False),
                dtype=np.float32,
            )
            cos_sim = float(np.sum(q_emb * r_emb, axis=1)[0])
            diff = q_emb - r_emb
            abs_diff = np.abs(diff)
            hadamard = q_emb * r_emb

            if "rf_model" in self._bundle:
                # Pipeline 2 v4 Contrastive bundle (semantic_only scalars + Platt calibrator)
                feat_v4: Dict[str, float] = {
                    "sbert_cosine": cos_sim,
                    "sbert_l2_dist": float(np.linalg.norm(diff, axis=1)[0]),
                    "sbert_l1_mean": float(np.mean(abs_diff, axis=1)[0]),
                    "sbert_hadamard_mean": float(np.mean(hadamard, axis=1)[0]),
                }
                if self._bundle.get("pca") is not None:
                    pca_vals = self._bundle["pca"].transform(np.hstack([hadamard, abs_diff]))[0]
                    for i, v in enumerate(pca_vals):
                        feat_v4[f"sbert_pca_{i+1}"] = float(v)
                if self._bundle.get("tfidf_vectorizer") is not None:
                    feat_v4.update(_extract_single_structured_features(q, r))
                    tfidf_vec = self._bundle["tfidf_vectorizer"]
                    q_vec = tfidf_vec.transform([q])
                    r_vec = tfidf_vec.transform([r])
                    feat_v4["char_tfidf_sim"] = float(q_vec.multiply(r_vec).sum())

                feature_names = list(self._bundle["feature_names"])
                X = pd.DataFrame([[feat_v4[name] for name in feature_names]], columns=feature_names)
                clf = self._bundle["rf_model"]
                threshold = float(self._bundle.get("threshold", 0.49))
                p_raw = float(clf.predict_proba(X)[0, 1])
                calibrator = self._bundle.get("calibrator")
                if calibrator is not None:
                    clipped = float(np.clip(p_raw, 1e-6, 1.0 - 1e-6))
                    logit = np.array([[float(np.log(clipped / (1.0 - clipped)))]], dtype=float)
                    prob = float(calibrator.predict_proba(logit)[0, 1])
                else:
                    prob = p_raw
            else:
                # Legacy v1 bundle (PCA + TF-IDF + 18 linguistic features)
                feat: Dict[str, float] = {
                    "sbert_cosine_sim": cos_sim,
                    "sbert_l2_distance": float(np.linalg.norm(diff, axis=1)[0]),
                    "sbert_l1_distance": float(np.sum(abs_diff, axis=1)[0]),
                    "sbert_abs_diff_mean": float(np.mean(abs_diff, axis=1)[0]),
                    "sbert_abs_diff_std": float(np.std(abs_diff, axis=1)[0]),
                    "sbert_abs_diff_max": float(np.max(abs_diff, axis=1)[0]),
                    "sbert_hadamard_mean": float(np.mean(hadamard, axis=1)[0]),
                    "sbert_hadamard_std": float(np.std(hadamard, axis=1)[0]),
                    "sbert_hadamard_max": float(np.max(hadamard, axis=1)[0]),
                }

                inter = np.hstack([hadamard, abs_diff])
                pca_vals = self._bundle["pca"].transform(inter)[0]
                for i, v in enumerate(pca_vals):
                    feat[f"sbert_pca_{i+1}"] = float(v)

                feat.update(_extract_single_structured_features(q, r))

                tfidf_vec = self._bundle["tfidf_vectorizer"]
                q_vec = tfidf_vec.transform([q])
                r_vec = tfidf_vec.transform([r])
                feat["char_tfidf_sim"] = float(q_vec.multiply(r_vec).sum())

                feature_names = self._bundle["feature_names"]
                X = pd.DataFrame([[feat[name] for name in feature_names]], columns=feature_names)

                clf = self._bundle["classifier"]
                threshold = float(self._bundle.get("threshold", 0.5))
                prob = float(clf.predict_proba(X)[0, 1])

            pred_int = int(prob >= threshold)
            pred_class = "RELEVANT" if pred_int == 1 else "IRRELEVANT"

            # Uncertainty band: within +/- 0.10 of decision threshold
            uncertain = abs(prob - threshold) < 0.10
            if uncertain:
                display_label = "Uncertain — Requires Clarification"
            elif pred_class == "RELEVANT":
                display_label = "Relevant Response"
            else:
                display_label = "Needs Clarification (Low Relevance)"

            return {
                "status": "EVALUATED",
                "predicted_class": pred_class,
                "display_label": display_label,
                "relevance_probability": round(prob, 4),
                "sbert_cosine_similarity": round(cos_sim, 4),
                "threshold": threshold,
                "uncertainty_flag": uncertain,
                "model_version": self._resolved_bundle_version(),
            }
        except Exception as exc:
            logger.exception("SBERT-RF inference error: %s", exc)
            return {
                "status": "INFERENCE_ERROR",
                "predicted_class": None,
                "display_label": "Requires Manual Review",
                "relevance_probability": None,
                "sbert_cosine_similarity": None,
                "uncertainty_flag": True,
                "model_version": self.model_version,
            }


# Global singleton instance
sbert_rf_classifier_service = SbertRfClassifierService()

"""
Document Authenticity Service for OFPHIL V2.

Adheres strictly to the approved open-source architecture under pin#arch:
- Document Upload -> SHA-256 Hash Generation -> Image Preprocessing
- ResNet-50 Document Classification / Category Mapping
- PaddleOCR PP-OCRv6 Text Extraction
- Digital Image Forensics (ELA, Noise Inconsistency, Chromatic Dispersion, ORB CMFD, Edge/Gradient analysis)
- Signature & Stamp Screening (YOLO11s ofphil_yolo_detector + morphological fallback)
- Evidence Aggregation Engine (Defensible, multi-indicator, non-binary screening)

Screening Statuses:
1. NO_SUSPICIOUS_INDICATORS
2. NEEDS_VERIFICATION
3. FLAGGED_FOR_MANUAL_REVIEW
4. INSUFFICIENT_IMAGE_QUALITY

Individual Module Statuses:
- PASSED
- SUSPICIOUS
- NOT_EVALUATED
- INSUFFICIENT_EVIDENCE
"""
import datetime
import hashlib
import io
import json
import logging
import time
import uuid
from pathlib import Path

logger = logging.getLogger(__name__)
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image

from app.core.config import get_settings
from app.core.paths import STORAGE_DIR, UPLOAD_STORAGE_DIR
from app.services.file_security import sanitize_filename, validate_file_upload
from app.services.mock_store import db_store
from app.services.document_screening.forgery_detection.forensic_analyzer import DocumentForensicAnalyzer
from app.services.document_screening.forgery_detection.edgedoc_service import edgedoc_forgery_service
from app.services.document_screening.validation.evidence_aggregation import (
    evidence_aggregation_engine,
    ScreeningAssessment,
)
from app.services.document_screening.classification.resnet_classifier import resnet50_classifier
from app.services.document_screening.ocr.field_extractor import (
    extract_essential_fields,
    reconstruct_reading_order,
)
from app.services.document_screening.signature_screening.signature_verification_service import signature_screening_service
from app.services.document_screening.stamp_seal_screening.stamp_verification_service import stamp_seal_screening_service

settings = get_settings()

ORIGINALS_DIR = UPLOAD_STORAGE_DIR / "originals"
ORIGINALS_DIR.mkdir(parents=True, exist_ok=True)
FORENSICS_DIR = UPLOAD_STORAGE_DIR / "forensics"
FORENSICS_DIR.mkdir(parents=True, exist_ok=True)
REGISTRY_FILE = STORAGE_DIR / "documents_registry.json"

from app.services.document_screening.checkpoints import (
    resolve_stage4c_checkpoint,
    resolve_trocr_checkpoint,
    resolve_yolo11n_checkpoint,
)
from app.services.document_screening.detection.yolo_detector import YOLODocumentDetector
from app.services.document_screening.forgery_detection.stage4_forgery_service import stage4_forgery_service

_yolo_resolved, _yolo_candidates = resolve_yolo11n_checkpoint()
YOLO_WEIGHTS_PATH = _resolved_yolo if (_resolved_yolo := _yolo_resolved) else _yolo_candidates[0]
_yolo_document_detector = YOLODocumentDetector()


def _utc_now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


class DocumentAuthenticityService:
    def __init__(self) -> None:
        self._records: Dict[str, Dict[str, Any]] = {}
        self.forensic_analyzer = DocumentForensicAnalyzer()
        self.aggregation_engine = evidence_aggregation_engine
        self.resnet_classifier = resnet50_classifier
        self.edgedoc_service = edgedoc_forgery_service
        self.signature_screener = signature_screening_service
        self.stamp_screener = stamp_seal_screening_service
        self._paddle_ocr = None
        self._load_registry()

    def _init_yolo(self) -> None:
        if YOLO_WEIGHTS_PATH.exists():
            try:
                from ultralytics import YOLO
                self._yolo_model = YOLO(str(YOLO_WEIGHTS_PATH))
            except Exception:
                self._yolo_model = None

    def _init_paddle_ocr(self) -> None:
        if self._paddle_ocr is None:
            try:
                import os
                os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
                from paddleocr import PaddleOCR
                try:
                    self._paddle_ocr = PaddleOCR(use_textline_orientation=True, lang="en")
                except TypeError:
                    self._paddle_ocr = PaddleOCR(use_angle_cls=True, lang="en")
            except Exception as exc:
                logger.warning(f"[OCR] PaddleOCR initialization failed ({type(exc).__name__}): {exc}")
                self._paddle_ocr = None

    def _load_registry(self) -> None:
        if REGISTRY_FILE.exists():
            try:
                data = json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    self._records = {
                        k: self._decrypt_record_from_disk(v) if isinstance(v, dict) else v
                        for k, v in data.items()
                    }
            except Exception:
                self._records = {}

        # Ensure all seeded documents from db_store are registered without false "Authentic"
        for doc in db_store.documents:
            doc_id = doc.get("id")
            if doc_id and doc_id not in self._records:
                self._records[doc_id] = self._build_initial_record(
                    doc_id=doc_id,
                    filename=doc.get("filename", f"{doc_id}.pdf"),
                    document_type=doc.get("document_type", "Barangay Indigency Certificate"),
                    patient_id=doc.get("patient_id", "M26-11-00001"),
                    patient_name=doc.get("patient_name", "Juan Dela Cruz"),
                    file_size=doc.get("file_size_bytes", 1024),
                    mime_type="application/pdf" if str(doc.get("filename")).endswith(".pdf") else "image/jpeg",
                    sha256=doc.get("sha256_hash") or hashlib.sha256(doc_id.encode()).hexdigest(),
                    storage_path="",
                    uploaded_at=doc.get("uploaded_at") or _utc_now_iso(),
                    uploaded_by="system_seed",
                )

        # Migrate existing registry items to use approved screening statuses
        updated = False
        for doc_id, rec in self._records.items():
            auth_obj = rec.setdefault("authenticity_result", {})
            current_cls = auth_obj.get("authenticity_classification") or rec.get("authenticity_classification")
            if current_cls in {"Authentic", "Suspicious", "Counterfeit"}:
                # Map old 3-tier to approved 4-tier screening statuses
                if current_cls == "Authentic":
                    new_status = "NO_SUSPICIOUS_INDICATORS"
                    new_risk = "LOW"
                    new_summary = "No suspicious forensic indicators detected across evaluated screening modules."
                elif current_cls == "Counterfeit":
                    new_status = "FLAGGED_FOR_MANUAL_REVIEW"
                    new_risk = "HIGH"
                    new_summary = "Flagged forensic anomaly or structural discrepancy requiring closer manual inspection."
                else:
                    new_status = "NEEDS_VERIFICATION"
                    new_risk = "UNDETERMINED"
                    new_summary = "Partial forensic evidence or missing metadata; caseworker verification recommended."

                auth_obj["screening_status"] = new_status
                auth_obj["tamper_risk"] = new_risk
                auth_obj["authenticity_summary"] = new_summary
                auth_obj["authenticity_classification"] = new_status
                rec["screening_status"] = new_status
                rec["tamper_risk"] = new_risk
                rec["authenticity_classification"] = new_status
                rec["authenticity_summary"] = new_summary
                rec["verification_status"] = new_status
                updated = True

            sp = Path(rec.get("storage_path") or "")
            if not rec.get("storage_path") or not sp.exists():
                fname = sanitize_filename(rec.get("filename") or f"{doc_id}.pdf")
                target_path = ORIGINALS_DIR / f"{doc_id}_{fname}"
                if not target_path.exists():
                    ext = target_path.suffix.lower()
                    text_body = rec.get("extracted_text") or f"OFPHIL Document Record: {fname} ({rec.get('patient_id')})"
                    if ext == ".pdf":
                        pdf_bytes = self._build_minimal_pdf(text_body)
                        target_path.write_bytes(pdf_bytes)
                        rec["mime_type"] = "application/pdf"
                        rec["file_size_bytes"] = len(pdf_bytes)
                    else:
                        img_bytes = self._build_minimal_image(text_body, ext)
                        target_path.write_bytes(img_bytes)
                        rec["mime_type"] = "image/png" if ext == ".png" else "image/jpeg"
                        rec["file_size_bytes"] = len(img_bytes)
                rec["storage_path"] = str(target_path)
                rec["sha256_hash"] = hashlib.sha256(target_path.read_bytes()).hexdigest()
                updated = True

        if updated or not REGISTRY_FILE.exists():
            self._save_registry()

    def _build_initial_record(
        self,
        doc_id: str,
        filename: str,
        document_type: str,
        patient_id: str,
        patient_name: str,
        file_size: int,
        mime_type: str,
        sha256: str,
        storage_path: str,
        uploaded_at: str,
        uploaded_by: str,
        assessment_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        return {
            "id": doc_id,
            "patient_id": patient_id,
            "patient_name": patient_name,
            "assessment_id": assessment_id,
            "filename": filename,
            "document_type": document_type,
            "file_size_bytes": file_size,
            "mime_type": mime_type,
            "sha256_hash": sha256,
            "storage_path": storage_path,
            "uploaded_at": uploaded_at,
            "uploaded_by": uploaded_by,
            "status": "UPLOADED",
            "processing_status": "UPLOADED",
            "ocr_processed": False,
            "screening_status": "NEEDS_VERIFICATION",
            "authenticity_classification": "NEEDS_VERIFICATION",
            "tamper_risk": "UNDETERMINED",
            "verification_status": "NEEDS_VERIFICATION",
            "authenticity_summary": "Document uploaded and hashed. Pending automated processing.",
            "seal_detected": None,
            "signature_status": "NOT_EVALUATED",
            "stamp_status": "NOT_EVALUATED",
            "extracted_text": None,
            "processing_state": {
                "job_id": None,
                "processing_status": "UPLOADED",
                "engine_version": "ofphil-docproc-v2.0",
                "started_at": None,
                "completed_at": None,
                "processing_time_ms": None,
                "unavailable_checks": [],
                "error_message": None,
            },
            "ocr_result": {
                "status": "NOT_EVALUATED",
                "engine_used": "PaddleOCR PP-OCRv6",
                "engine_version": "ppocr-v6",
                "extracted_text": None,
                "confidence_score": None,
                "fields_detected": {},
                "missing_information": [],
                "unavailable_reason": "Processing not started",
            },
            "signature_result": {
                "status": "NOT_EVALUATED",
                "presence": False,
                "signature_status": "NOT_EVALUATED",
                "signatures_detected_count": 0,
                "regions": [],
                "engine_version": "YOLO11s-OFPHIL",
                "disclaimer": "Signature presence detection only; does not establish signer identity or signature authenticity.",
            },
            "stamp_result": {
                "status": "NOT_EVALUATED",
                "presence": False,
                "stamp_status": "NOT_EVALUATED",
                "stamps_detected_count": 0,
                "regions": [],
                "engine_version": "YOLO11s-OFPHIL",
                "disclaimer": "Stamp/seal screening only; does not establish official issuing authority legitimacy.",
            },
            "forensics_result": {
                "resolution_analysis": {"status": "NOT_EVALUATED", "details": "Pending processing"},
                "metadata_analysis": {"status": "NOT_EVALUATED", "details": "Pending processing"},
                "ela_analysis": {"status": "NOT_EVALUATED", "details": "Pending processing"},
                "noise_analysis": {"status": "NOT_EVALUATED", "details": "Pending processing"},
                "chromatic_analysis": {"status": "NOT_EVALUATED", "details": "Pending processing"},
                "edge_analysis": {"status": "NOT_EVALUATED", "details": "Pending processing"},
                "copy_move_analysis": {"status": "NOT_EVALUATED", "details": "Pending processing"},
            },
            "authenticity_result": {
                "status": "NEEDS_VERIFICATION",
                "screening_status": "NEEDS_VERIFICATION",
                "authenticity_classification": "NEEDS_VERIFICATION",
                "tamper_risk": "UNDETERMINED",
                "tamper_risk_level": "UNDETERMINED",
                "reason": "Document uploaded and hashed. Pending automated forensic screening.",
                "authenticity_summary": "Pending automated forensic screening.",
                "supporting_evidence": [],
                "indicators": {},
                "unavailable_checks": [],
                "engine_version": "ofphil-docproc-v2.0",
                "disclaimer": "Evidence-based screening. Missing indicators do not constitute proof of authenticity.",
            },
            "manual_review": None,
        }

    def _encrypt_field_if_configured(self, value: Any) -> Any:
        import os
        if value is None:
            return value
        if isinstance(value, str) and value.startswith("enc:aes256gcm:"):
            return value
        require_enc = os.environ.get("OFPHIL_REQUIRE_ENCRYPTION", "").strip().lower() in ("1", "true", "yes")
        key_b64 = os.environ.get("OFPHIL_ENCRYPTION_KEY_B64", "").strip()
        if not key_b64:
            if require_enc:
                raise RuntimeError("Encryption required (OFPHIL_REQUIRE_ENCRYPTION=true) but OFPHIL_ENCRYPTION_KEY_B64 is not set.")
            return value
        try:
            import base64
            from security.encryption import encrypt_bytes
            raw = json.dumps(value, ensure_ascii=False).encode("utf-8")
            token = base64.urlsafe_b64encode(encrypt_bytes(raw)).decode("ascii")
            return f"enc:aes256gcm:{token}"
        except Exception as exc:
            if require_enc:
                raise RuntimeError(f"Encryption failed under strict mode: {exc}") from exc
            return value

    def _decrypt_field_if_encrypted(self, value: Any) -> Any:
        if not isinstance(value, str) or not value.startswith("enc:aes256gcm:"):
            return value
        try:
            import base64
            from security.encryption import decrypt_bytes
            raw = decrypt_bytes(base64.urlsafe_b64decode(value[len("enc:aes256gcm:"):].encode("ascii")))
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return value

    def _encrypt_record_for_disk(self, rec: Dict[str, Any]) -> Dict[str, Any]:
        import copy
        out = copy.deepcopy(rec)
        for key in ("patient_name", "extracted_text"):
            if key in out and out[key] is not None:
                out[key] = self._encrypt_field_if_configured(out[key])
        if isinstance(out.get("ocr_result"), dict):
            ocr = out["ocr_result"]
            if ocr.get("extracted_text") is not None:
                ocr["extracted_text"] = self._encrypt_field_if_configured(ocr["extracted_text"])
            if ocr.get("fields_detected") is not None:
                ocr["fields_detected"] = self._encrypt_field_if_configured(ocr["fields_detected"])
        return out

    def _decrypt_record_from_disk(self, rec: Dict[str, Any]) -> Dict[str, Any]:
        for key in ("patient_name", "extracted_text"):
            if key in rec:
                rec[key] = self._decrypt_field_if_encrypted(rec[key])
        if isinstance(rec.get("ocr_result"), dict):
            ocr = rec["ocr_result"]
            if "extracted_text" in ocr:
                ocr["extracted_text"] = self._decrypt_field_if_encrypted(ocr["extracted_text"])
            if "fields_detected" in ocr:
                ocr["fields_detected"] = self._decrypt_field_if_encrypted(ocr["fields_detected"])
        return rec

    def read_document_bytes(self, document_id: str) -> bytes:
        """Read and transparently decrypt original document bytes in memory if encrypted at rest."""
        rec = self._records.get(document_id)
        if not rec:
            raise FileNotFoundError(f"Document record '{document_id}' not found.")
        sp = Path(rec.get("storage_path") or "")
        if not sp.is_file():
            raise FileNotFoundError(f"Document file not found for '{document_id}'.")
        raw = sp.read_bytes()
        if rec.get("file_encrypted") or str(sp).endswith(".enc"):
            from security.encryption import decrypt_bytes
            return decrypt_bytes(raw)
        return raw

    def verify_document_integrity(self, document_id: str) -> Dict[str, Any]:
        """Verify stored SHA-256 hash(es) against the document file on disk (supports plaintext & AES-256-GCM .enc)."""
        rec = self._records.get(document_id)
        if not rec:
            return {"document_id": document_id, "status": "RECORD_NOT_FOUND", "verified": False}
        expected_hash = rec.get("sha256_hash") or rec.get("file_hash")
        sp = Path(rec.get("storage_path") or "")
        if not sp.is_file():
            return {
                "document_id": document_id,
                "status": "FILE_MISSING",
                "verified": False,
                "expected_sha256": expected_hash,
                "actual_sha256": None,
            }
        disk_bytes = sp.read_bytes()
        is_enc = bool(rec.get("file_encrypted") or str(sp).endswith(".enc"))
        if is_enc:
            actual_ct_hash = hashlib.sha256(disk_bytes).hexdigest()
            expected_ct_hash = rec.get("ciphertext_sha256")
            if expected_ct_hash and actual_ct_hash != expected_ct_hash:
                return {
                    "document_id": document_id,
                    "status": "INTEGRITY_MISMATCH",
                    "verified": False,
                    "encrypted_at_rest": True,
                    "expected_ciphertext_sha256": expected_ct_hash,
                    "actual_ciphertext_sha256": actual_ct_hash,
                }
            try:
                from security.encryption import decrypt_bytes
                plain_bytes = decrypt_bytes(disk_bytes)
            except Exception:
                return {
                    "document_id": document_id,
                    "status": "INTEGRITY_MISMATCH",
                    "verified": False,
                    "encrypted_at_rest": True,
                    "details": "AES-256-GCM authentication tag verification failed.",
                }
            actual_hash = hashlib.sha256(plain_bytes).hexdigest()
            matched = bool(expected_hash) and (actual_hash == expected_hash)
            return {
                "document_id": document_id,
                "status": "VERIFIED" if matched else "INTEGRITY_MISMATCH",
                "verified": matched,
                "encrypted_at_rest": True,
                "expected_sha256": expected_hash,
                "actual_sha256": actual_hash,
                "ciphertext_sha256": actual_ct_hash,
            }
        actual_hash = hashlib.sha256(disk_bytes).hexdigest()
        matched = bool(expected_hash) and (actual_hash == expected_hash)
        return {
            "document_id": document_id,
            "status": "VERIFIED" if matched else "INTEGRITY_MISMATCH",
            "verified": matched,
            "encrypted_at_rest": False,
            "expected_sha256": expected_hash,
            "actual_sha256": actual_hash,
        }

    def _save_registry(self) -> None:
        try:
            REGISTRY_FILE.parent.mkdir(parents=True, exist_ok=True)
            serialized = {doc_id: self._encrypt_record_for_disk(rec) for doc_id, rec in self._records.items()}
            REGISTRY_FILE.write_text(json.dumps(serialized, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _build_minimal_pdf(self, text: str) -> bytes:
        clean_lines = [line.replace("(", "[").replace(")", "]") for line in (text or "OFPHIL Document").splitlines()[:15]]
        tj_lines = " T* ".join(f"({line}) Tj" for line in clean_lines)
        stream = f"BT /F1 11 Tf 45 740 Td 16 TL {tj_lines} ET".encode("latin-1", errors="ignore")
        obj1 = b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        obj2 = b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
        obj3 = b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n"
        obj4 = f"4 0 obj << /Length {len(stream)} >> stream\n".encode("ascii") + stream + b"\nendstream endobj\n"
        obj5 = b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n"
        header = b"%PDF-1.4\n"
        body = b""
        offsets = []
        cursor = len(header)
        for o in (obj1, obj2, obj3, obj4, obj5):
            offsets.append(cursor)
            body += o
            cursor += len(o)
        xref = f"xref\n0 6\n0000000000 65535 f \n".encode("ascii")
        for off in offsets:
            xref += f"{off:010d} 00000 n \n".encode("ascii")
        trailer = f"trailer << /Size 6 /Root 1 0 R >>\nstartxref\n{cursor}\n%%EOF\n".encode("ascii")
        return header + body + xref + trailer

    def _build_minimal_image(self, text: str, ext: str) -> bytes:
        try:
            img = Image.new("RGB", (720, 480), color=(250, 251, 248))
            from PIL import ImageDraw
            draw = ImageDraw.Draw(img)
            draw.rectangle([(16, 16), (704, 464)], outline=(11, 107, 58), width=3)
            draw.text((36, 36), "OFPHIL CLINICAL PATIENT DOCUMENT", fill=(11, 107, 58))
            y = 75
            for line in (text or "").splitlines()[:12]:
                draw.text((36, y), line, fill=(16, 36, 26))
                y += 26
            buf = io.BytesIO()
            fmt = "PNG" if ext == ".png" else "JPEG"
            img.save(buf, format=fmt)
            return buf.getvalue()
        except Exception:
            return b"\x89PNG\r\n\x1a\n"

    def list_documents(self, patient_id: Optional[str] = None) -> List[Dict[str, Any]]:
        docs = list(self._records.values())
        if patient_id:
            docs = [d for d in docs if d.get("patient_id") == patient_id]
        docs.sort(key=lambda d: d.get("uploaded_at", ""), reverse=True)
        return docs

    def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        return self._records.get(document_id)

    def save_uploaded_document(
        self,
        filename: str,
        content: bytes,
        content_type: Optional[str],
        document_type: str,
        patient_id: str,
        patient_name: str,
        assessment_id: Optional[str] = None,
        uploaded_by: str = "msw_lead",
    ) -> Dict[str, Any]:
        clean_filename = sanitize_filename(filename)
        validate_file_upload(
            filename=clean_filename,
            file_size=len(content),
            max_size_mb=settings.MAX_UPLOAD_SIZE_MB,
            file_content=content,
        )

        import os
        doc_id = f"doc-{uuid.uuid4().hex[:10]}"
        sha256 = hashlib.sha256(content).hexdigest()
        require_enc = os.environ.get("OFPHIL_REQUIRE_ENCRYPTION", "").strip().lower() in ("1", "true", "yes")
        key_b64 = os.environ.get("OFPHIL_ENCRYPTION_KEY_B64", "").strip()
        file_encrypted = False
        ciphertext_sha256 = None

        if key_b64:
            from security.encryption import encrypt_bytes
            encrypted_payload = encrypt_bytes(content)
            storage_filename = f"{doc_id}_{clean_filename}.enc"
            storage_path = ORIGINALS_DIR / storage_filename
            storage_path.write_bytes(encrypted_payload)
            file_encrypted = True
            ciphertext_sha256 = hashlib.sha256(encrypted_payload).hexdigest()
        elif require_enc:
            raise RuntimeError("Encryption required (OFPHIL_REQUIRE_ENCRYPTION=true) but OFPHIL_ENCRYPTION_KEY_B64 is not set.")
        else:
            storage_filename = f"{doc_id}_{clean_filename}"
            storage_path = ORIGINALS_DIR / storage_filename
            storage_path.write_bytes(content)

        record = self._build_initial_record(
            doc_id=doc_id,
            filename=clean_filename,
            document_type=document_type,
            patient_id=patient_id,
            patient_name=patient_name,
            file_size=len(content),
            mime_type=content_type or "application/octet-stream",
            sha256=sha256,
            storage_path=str(storage_path),
            uploaded_at=_utc_now_iso(),
            uploaded_by=uploaded_by,
            assessment_id=assessment_id,
        )
        record["file_encrypted"] = file_encrypted
        record["ciphertext_sha256"] = ciphertext_sha256

        self._records[doc_id] = record
        self._save_registry()
        db_store.documents.insert(0, record)
        return record

    def _init_pipeline_progress(self, job_id: str) -> Dict[str, Any]:
        stage_defs = [
            ("preprocessing", "Preprocessing — Quality Assessment, Cleaning, Standardization & Security"),
            ("classification", "Stage 1 — Document Classification (ResNet-50)"),
            ("ocr", "Stage 2 — Document Information Extraction"),
            ("element_localization", "Stage 3 — Element Localization (YOLO11n: Signature, Logo, Seal/Stamp)"),
            ("authenticity_analysis", "Stage 4 — Authenticity & Manipulation Analysis (4A, 4B, 4C & Forensics)"),
            ("information_validation", "Stage 5 — Information Validation & Consolidated Output"),
        ]
        return {
            "job_id": job_id,
            "current_stage": "preprocessing",
            "overall_status": "QUEUED",
            "completed_stages": 0,
            "total_stages": len(stage_defs),
            "overall_progress_pct": 0.0,
            "last_updated": _utc_now_iso(),
            "stages": [
                {
                    "key": key,
                    "label": label,
                    "status": "PENDING",
                    "started_at": None,
                    "completed_at": None,
                    "duration_ms": None,
                    "details": None,
                    "error": None,
                }
                for key, label in stage_defs
            ],
        }

    def _update_stage(
        self,
        doc: Dict[str, Any],
        stage_key: str,
        status: str,
        details: Optional[str] = None,
        error: Optional[str] = None,
        duration_ms: Optional[float] = None,
    ) -> None:
        progress = doc.get("pipeline_progress")
        if not progress or "stages" not in progress:
            return
        now = _utc_now_iso()
        terminal_statuses = {"COMPLETED", "SKIPPED", "NOT_CONFIGURED", "FAILED"}
        for st in progress["stages"]:
            if st["key"] == stage_key:
                st["status"] = status
                if status == "PROCESSING" and not st.get("started_at"):
                    st["started_at"] = now
                if status in terminal_statuses:
                    if not st.get("started_at"):
                        st["started_at"] = now
                    st["completed_at"] = now
                if duration_ms is not None:
                    st["duration_ms"] = round(duration_ms, 2)
                if details is not None:
                    st["details"] = details
                if error is not None:
                    st["error"] = error
                break
        done_count = sum(1 for s in progress["stages"] if s["status"] in terminal_statuses)
        progress["completed_stages"] = done_count
        progress["overall_progress_pct"] = round((done_count / max(1, progress["total_stages"])) * 100.0, 1)
        progress["current_stage"] = stage_key
        progress["last_updated"] = now
        if status == "PROCESSING":
            progress["overall_status"] = "PROCESSING"
        self._save_registry()

    def queue_processing(self, document_id: str, assessment_id: Optional[str] = None) -> Dict[str, Any]:
        doc = self._records.get(document_id)
        if not doc:
            raise KeyError(f"Document {document_id} not found")
        job_id = f"job-{uuid.uuid4().hex[:8]}"
        if assessment_id:
            doc["assessment_id"] = assessment_id
        doc["processing_state"] = {
            "job_id": job_id,
            "processing_status": "QUEUED",
            "engine_version": "ofphil-docproc-v2.0",
            "started_at": _utc_now_iso(),
            "completed_at": None,
            "processing_time_ms": None,
            "unavailable_checks": [],
            "error_message": None,
        }
        doc["pipeline_progress"] = self._init_pipeline_progress(job_id)
        doc["status"] = "QUEUED"
        doc["processing_status"] = "QUEUED"
        self._save_registry()
        return doc["processing_state"]

    def run_processing_pipeline(
        self,
        document_id: str,
        ocr_engine: str = "auto",
        run_forensics: bool = True,
        run_signature_detection: bool = True,
    ) -> Dict[str, Any]:
        doc = self._records.get(document_id)
        if not doc:
            return {}

        t0 = time.perf_counter()
        job_id = (doc.get("processing_state") or {}).get("job_id") or f"job-{uuid.uuid4().hex[:8]}"
        doc["processing_state"]["processing_status"] = "PROCESSING"
        doc["processing_state"]["job_id"] = job_id
        doc["processing_state"]["error_message"] = None
        doc["status"] = "PROCESSING"
        doc["processing_status"] = "PROCESSING"
        self._save_registry()

        try:
            return self._execute_processing_pipeline(
                doc=doc,
                job_id=job_id,
                t0=t0,
                ocr_engine=ocr_engine,
                run_forensics=run_forensics,
                run_signature_detection=run_signature_detection,
            )
        except Exception as exc:
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            if doc.get("pipeline_progress"):
                doc["pipeline_progress"]["overall_status"] = "FAILED"
                doc["pipeline_progress"]["last_updated"] = _utc_now_iso()
            doc["processing_state"]["processing_status"] = "FAILED"
            doc["processing_state"]["completed_at"] = _utc_now_iso()
            doc["processing_state"]["processing_time_ms"] = elapsed_ms
            doc["processing_state"]["error_message"] = f"Pipeline error ({type(exc).__name__}): {exc}"
            doc["status"] = "FAILED"
            doc["processing_status"] = "FAILED"
            doc["screening_status"] = "NEEDS_VERIFICATION"
            doc["verification_status"] = "NEEDS_VERIFICATION"
            doc["authenticity_summary"] = f"Automated screening failed ({type(exc).__name__}). Retry or perform manual MSW review."
            self._save_registry()
            return doc

    def _execute_processing_pipeline(
        self,
        doc: Dict[str, Any],
        job_id: str,
        t0: float,
        ocr_engine: str = "auto",
        run_forensics: bool = True,
        run_signature_detection: bool = True,
    ) -> Dict[str, Any]:

        storage_path = Path(doc.get("storage_path", ""))
        if not storage_path.exists():
            doc["processing_state"]["processing_status"] = "FAILED"
            doc["processing_state"]["error_message"] = "Immutable original file missing from storage."
            doc["processing_state"]["completed_at"] = _utc_now_iso()
            doc["status"] = "FAILED"
            doc["processing_status"] = "FAILED"
            self._save_registry()
            return doc

        raw_bytes = storage_path.read_bytes()
        ext = storage_path.suffix.lower()
        is_pdf = ext == ".pdf" or raw_bytes.startswith(b"%PDF")

        unavailable_checks: List[str] = []
        if not doc.get("pipeline_progress"):
            doc["pipeline_progress"] = self._init_pipeline_progress(job_id)

        # Initial Step: Document Upload & Preprocessing
        s_t0 = time.perf_counter()
        self._update_stage(doc, "preprocessing", "PROCESSING", details="Validating file format, decoding image, and preparing preprocessing pipeline.")
        img_bgr: Optional[np.ndarray] = None
        if not is_pdf:
            try:
                img_bgr = cv2.imdecode(np.frombuffer(raw_bytes, np.uint8), cv2.IMREAD_COLOR)
            except Exception:
                img_bgr = None
        pre_ms = (time.perf_counter() - s_t0) * 1000.0
        if not is_pdf and img_bgr is None:
            self._update_stage(doc, "preprocessing", "FAILED", details="Failed to decode image payload.", error="Image decode failed.", duration_ms=pre_ms)
        else:
            dims = f"{img_bgr.shape[1]}x{img_bgr.shape[0]} px" if img_bgr is not None else "PDF document"
            self._update_stage(doc, "preprocessing", "COMPLETED", details=f"File validated and decoded ({dims}).", duration_ms=pre_ms)

        # Stage 1: ResNet-50 Document Classification (CNN)
        s_t0 = time.perf_counter()
        self._update_stage(doc, "classification", "PROCESSING", details="Running ResNet-50 (CNN) document category classification.")
        classification_result = self.resnet_classifier.classify_image(
            image_bytes=raw_bytes if not is_pdf else (raw_bytes[:4096]),
            claimed_document_type=doc.get("document_type", "certificate_of_indigency")
        )
        doc["classification_result"] = classification_result
        doc_category = classification_result.get("predicted_category") or doc.get("document_type", "certificate_of_indigency")
        cls_ms = (time.perf_counter() - s_t0) * 1000.0
        self._update_stage(
            doc,
            "classification",
            "COMPLETED",
            details=f"Predicted: {classification_result.get('category_name') or doc_category}",
            duration_ms=cls_ms,
        )

        # Stage 2: Document Information Extraction (PaddleOCR primary, EasyOCR fallback)
        s_t0 = time.perf_counter()
        self._update_stage(doc, "ocr", "PROCESSING", details="Extracting document text and structured fields.")
        extracted_text: Optional[str] = None
        ocr_confidence: Optional[float] = None
        ocr_status = "NOT_EVALUATED"
        ocr_unavailable_reason = None
        engine_used = "UNAVAILABLE"
        fallback_used = False

        if is_pdf:
            try:
                import pypdfium2 as pdfium
                pdf = pdfium.PdfDocument(raw_bytes)
                pages_text = []
                for idx in range(min(len(pdf), 3)):
                    page = pdf[idx]
                    tp = page.get_textpage()
                    pages_text.append(tp.get_text_range())
                joined = "\n".join([p.strip() for p in pages_text if p and p.strip()])
                if joined:
                    extracted_text = joined
                    ocr_confidence = 0.95
                    ocr_status = "COMPLETED"
                    engine_used = "pypdfium2-text"
                else:
                    ocr_status = "INSUFFICIENT_EVIDENCE"
                    ocr_unavailable_reason = "Scanned PDF without embedded text layer."
                    unavailable_checks.append("pdf_raster_ocr")
            except Exception as e:
                ocr_status = "INSUFFICIENT_EVIDENCE"
                ocr_unavailable_reason = f"PDF text extraction unavailable ({type(e).__name__})."
                unavailable_checks.append("pdf_text_extraction")
        else:
            if img_bgr is not None:
                extracted_text, ocr_confidence, ocr_status, ocr_unavailable_reason, detected_engine = self._run_paddle_ocr(img_bgr)
                if detected_engine:
                    engine_used = detected_engine
                    fallback_used = detected_engine != "PaddleOCR"
            else:
                ocr_status = "INSUFFICIENT_EVIDENCE"
                ocr_unavailable_reason = "Failed to decode image bytes."

        # Re-verify classification with extracted OCR keywords if initially low confidence
        if extracted_text and classification_result.get("classification_status") == "LOW_CONFIDENCE":
            classification_result = self.resnet_classifier.classify_image(
                image_bytes=raw_bytes if not is_pdf else (raw_bytes[:4096]),
                extracted_text=extracted_text,
                claimed_document_type=doc.get("document_type", "certificate_of_indigency")
            )
            doc["classification_result"] = classification_result
            doc_category = classification_result.get("predicted_category") or doc_category

        trocr_ckpt, _ = resolve_trocr_checkpoint()
        fields_detected = self._extract_structured_fields(extracted_text or "", doc.get("document_type", ""))
        doc["ocr_processed"] = extracted_text is not None and len(extracted_text.strip()) > 0
        doc["extracted_text"] = extracted_text
        doc["ocr_result"] = {
            "status": ocr_status,
            "engine_used": engine_used,
            "fallback_used": fallback_used,
            "trocr_status": "REGISTERED_LEGACY" if trocr_ckpt else "MODEL_NOT_CONFIGURED",
            "extracted_text": extracted_text,
            "confidence_score": ocr_confidence,
            "fields_detected": fields_detected,
            "missing_information": [] if extracted_text else ["No machine-readable text extracted"],
            "unavailable_reason": ocr_unavailable_reason,
        }
        ocr_ms = (time.perf_counter() - s_t0) * 1000.0
        logger.info(
            f"[OCR] doc_id={doc['id']} engine={engine_used} fallback={fallback_used} "
            f"status={ocr_status} conf={ocr_confidence} latency_ms={ocr_ms:.1f}"
        )
        self._update_stage(
            doc,
            "ocr",
            "COMPLETED" if ocr_status == "COMPLETED" else "FAILED",
            details=(
                "Document text and structured fields extracted."
                if ocr_status == "COMPLETED"
                else (ocr_unavailable_reason or "Incomplete document text extraction.")
            ),
            error=ocr_unavailable_reason,
            duration_ms=ocr_ms,
        )

        # Stage 3: Element Localization (YOLO11n Primary -> Optimized OpenCV Fallback: Signature, Logo, Seal/Stamp)
        s_t0 = time.perf_counter()
        self._update_stage(
            doc,
            "element_localization",
            "PROCESSING",
            details="Localizing Signature (with stroke segmentation), Logo, and Seal/Stamp elements.",
        )
        if is_pdf or img_bgr is None:
            sig_result = {
                "status": "NOT_EVALUATED",
                "presence": False,
                "signature_status": "NOT_EVALUATED",
                "signatures_detected_count": 0,
                "regions": [],
                "crop_artifacts": [],
                "stroke_artifacts": [],
                "engine_version": "OFPHIL-Signature-Screening-v2.2",
                "details": "Direct raster element localization unavailable for PDF format.",
                "disclaimer": "Signature presence detection only; does not establish signer identity or signature authenticity.",
            }
            stamp_result = {
                "status": "NOT_EVALUATED",
                "presence": False,
                "stamp_status": "NOT_EVALUATED",
                "stamps_detected_count": 0,
                "regions": [],
                "crop_artifacts": [],
                "engine_version": "OFPHIL-StampSeal-Screening-v2.2",
                "details": "Direct raster element localization unavailable for PDF format.",
                "disclaimer": "Stamp/seal screening only; does not establish official issuing authority legitimacy.",
            }
            logo_result = {
                "status": "NOT_EVALUATED",
                "presence": False,
                "logo_status": "NOT_EVALUATED",
                "logos_detected_count": 0,
                "regions": [],
                "crop_artifacts": [],
                "annotated_artifact": None,
                "engine_version": "OFPHIL-Element-Localization-v2.2",
                "details": "Direct raster logo localization unavailable for PDF format.",
            }
            yolo_ready = False
            yolo_boxes = []
        else:
            sig_stamp_dir = FORENSICS_DIR / doc["id"]
            yolo_ready, yolo_boxes = _yolo_document_detector.detect_if_loaded(img_bgr)
            doc["yolo_detections"] = [b.model_dump() for b in yolo_boxes]

            ext_sigs = None
            ext_stamps = None
            ext_logos = None
            if yolo_ready:
                ext_sigs = [
                    {
                        "bounding_box": [int(round(v)) for v in b.bbox],
                        "confidence": round(float(b.confidence), 4),
                        "source": "yolo11s",
                    }
                    for b in yolo_boxes
                    if "signature" in b.class_name.lower()
                ]
                ext_stamps = [
                    {
                        "bounding_box": [int(round(v)) for v in b.bbox],
                        "confidence": round(float(b.confidence), 4),
                        "geometry_type": "CIRCULAR_SEAL" if "seal" in b.class_name.lower() else "RECTANGULAR_STAMP",
                        "source": "yolo11s",
                    }
                    for b in yolo_boxes
                    if "stamp" in b.class_name.lower() or "seal" in b.class_name.lower()
                ]
                ext_logos = [
                    {
                        "bounding_box": [int(round(v)) for v in b.bbox],
                        "confidence": round(float(b.confidence), 4),
                        "source": "yolo11s",
                    }
                    for b in yolo_boxes
                    if "logo" in b.class_name.lower()
                ]

            sig_result = self.signature_screener.screen(
                img_bgr, output_dir=sig_stamp_dir, external_regions=ext_sigs
            )
            stamp_result = self.stamp_screener.screen(
                img_bgr, output_dir=sig_stamp_dir, external_regions=ext_stamps
            )
            logo_result = self.stamp_screener.screen_logos(
                img_bgr, output_dir=sig_stamp_dir, external_regions=ext_logos
            )
            loc_engine = "YOLO11s" if yolo_ready else "OpenCV Heuristic Fallback (YOLO11s weights not loaded)"
            sig_result["yolo11s_status"] = "LOADED" if yolo_ready else "MODEL_NOT_CONFIGURED"
            stamp_result["yolo11s_status"] = "LOADED" if yolo_ready else "MODEL_NOT_CONFIGURED"
            logo_result["yolo11s_status"] = "LOADED" if yolo_ready else "MODEL_NOT_CONFIGURED"
            sig_result["yolo11n_status"] = sig_result["yolo11s_status"]
            stamp_result["yolo11n_status"] = stamp_result["yolo11s_status"]
            logo_result["yolo11n_status"] = logo_result["yolo11s_status"]
            sig_result["localization_source"] = loc_engine
            stamp_result["localization_source"] = loc_engine
            logo_result["localization_source"] = loc_engine

        doc["signature_result"] = sig_result
        doc["signature_status"] = sig_result["signature_status"]
        doc["stamp_result"] = stamp_result
        doc["stamp_status"] = stamp_result["stamp_status"]
        doc["seal_detected"] = stamp_result["presence"]
        doc["logo_result"] = logo_result
        doc["logo_status"] = logo_result["logo_status"]
        doc["logo_detected"] = logo_result["presence"]
        doc["element_localization_result"] = {
            "yolo11n_status": "LOADED" if yolo_ready else "MODEL_NOT_CONFIGURED",
            "signatures_detected": sig_result.get("signatures_detected_count", 0),
            "logos_detected": logo_result.get("logos_detected_count", 0),
            "stamps_detected": stamp_result.get("stamps_detected_count", 0),
            "stroke_artifacts": sig_result.get("stroke_artifacts", []),
        }
        self._update_stage(
            doc,
            "element_localization",
            "SKIPPED" if (is_pdf or img_bgr is None) else "COMPLETED",
            details=(
                f"Signature: {sig_result['signature_status']} | "
                f"Logo: {logo_result['logo_status']} | "
                f"Seal/Stamp: {stamp_result['stamp_status']}."
            ),
            duration_ms=(time.perf_counter() - s_t0) * 1000.0,
        )

        # Stage 4: Authenticity & Manipulation Analysis (4A ID, 4B Doc, 4C Element RF & Forensics)
        s_t0 = time.perf_counter()
        self._update_stage(
            doc,
            "authenticity_analysis",
            "PROCESSING",
            details="Running Stage 4A Unified EfficientNetV2-S V6, Stage 4B Element-Level Forensics (OpenCV+skimage), and Stage 4C Digital & Structural Forensics.",
        )
        stage4_result = stage4_forgery_service.analyze_document(
            raw_bytes=raw_bytes,
            claimed_document_type=doc.get("document_type", ""),
            predicted_category=doc_category,
            is_pdf=is_pdf,
            fallback_bgr=img_bgr,
            extracted_text=extracted_text or "",
        )
        doc["edgedoc_result"] = stage4_result
        doc["forgery_result"] = stage4_result

        # Stage 4B — Element-Level Forensic Analysis (OpenCV + scikit-image; replaces legacy Random Forest)
        from app.services.element_forensic_analysis_service import analyze_document_elements_forensics
        from app.services.structural_consistency_service import analyze_structural_consistency

        yolo_elements: List[Dict[str, Any]] = []
        # Authoritative source: YOLO11s detections when loaded, falling back to screener regions
        if yolo_ready and yolo_boxes:
            for b in yolo_boxes:
                cname = b.class_name.upper()
                if "SIGNATURE" in cname:
                    el_cls = "SIGNATURE"
                elif "SEAL" in cname or "STAMP" in cname:
                    el_cls = "SEAL_OR_STAMP"
                elif "LOGO" in cname:
                    el_cls = "LOGO"
                else:
                    el_cls = cname
                box = [float(v) for v in b.bbox]
                if len(box) == 4:
                    yolo_elements.append({
                        "label": el_cls,
                        "class_name": el_cls,
                        "box": box,
                        "bbox_xyxy": box,
                        "confidence": round(float(b.confidence), 4),
                    })
        else:
            for el_cls, regs in (
                ("SIGNATURE", sig_result.get("regions") or []),
                ("LOGO", logo_result.get("regions") or []),
                ("SEAL_OR_STAMP", stamp_result.get("regions") or []),
            ):
                for r in regs:
                    box = None
                    conf = 0.0
                    if isinstance(r, (list, tuple)) and len(r) == 4:
                        box = [float(v) for v in r]
                    elif isinstance(r, dict):
                        conf = float(r.get("confidence", 0.0) or 0.0)
                        cand = r.get("bounding_box") or r.get("box") or r.get("bbox_xyxy") or r.get("bbox")
                        if isinstance(cand, (list, tuple)) and len(cand) == 4:
                            box = [float(v) for v in cand]
                        elif all(k in r for k in ("x1", "y1", "x2", "y2")):
                            box = [float(r["x1"]), float(r["y1"]), float(r["x2"]), float(r["y2"])]
                        elif all(k in r for k in ("x", "y", "w", "h")):
                            box = [float(r["x"]), float(r["y"]), float(r["x"]) + float(r["w"]), float(r["y"]) + float(r["h"])]
                    if box and len(box) == 4:
                        yolo_elements.append({
                            "label": el_cls,
                            "class_name": el_cls,
                            "box": box,
                            "bbox_xyxy": box,
                            "confidence": conf,
                        })

        stage4b_forensics = (
            analyze_document_elements_forensics(img_bgr, yolo_elements)
            if (img_bgr is not None and not is_pdf)
            else {"elements_evaluated": 0, "elements_localized": 0, "elements": [], "status": "NOT_EVALUATED"}
        )
        n_4b_eval = int(stage4b_forensics.get("elements_evaluated", 0))
        stage4b_forensics["elements_detected"] = len(yolo_elements)
        stage4b_forensics["elements_analyzed"] = n_4b_eval
        doc["stage4b_element_forensics"] = stage4b_forensics

        # Backend-only OpenCV QR Code detection (e.g., PhilSys National ID; not displayed in UI, not an ML model)
        try:
            qr_info: Dict[str, Any] = {"detected": False, "decoded_present": False, "bbox_xyxy": None, "engine": "opencv_qr_detector"}
            if img_bgr is not None and not is_pdf:
                qr_det = cv2.QRCodeDetector()
                qr_data, qr_pts, _ = qr_det.detectAndDecode(img_bgr)
                if qr_pts is not None and len(qr_pts) > 0:
                    pts = qr_pts.reshape(-1, 2)
                    qr_info["detected"] = True
                    qr_info["bbox_xyxy"] = [
                        int(np.min(pts[:, 0])),
                        int(np.min(pts[:, 1])),
                        int(np.max(pts[:, 0])),
                        int(np.max(pts[:, 1])),
                    ]
                    if qr_data and str(qr_data).strip():
                        qr_info["decoded_present"] = True
                        qr_info["payload_length"] = len(str(qr_data).strip())
            doc["qr_code_detection"] = qr_info
        except Exception:
            doc["qr_code_detection"] = {"detected": False, "decoded_present": False, "bbox_xyxy": None, "engine": "opencv_qr_detector"}

        # Experimental Stage 4B Element-Level Manipulation Screening (advisory only, feature-flagged)
        try:
            from app.services.stage4b_element_manipulation_service import stage4b_service
            doc["stage4b_element_manipulation"] = stage4b_service.screen_elements(img_bgr, yolo_elements)
        except Exception as _s4b_exc:
            doc["stage4b_element_manipulation"] = {
                "enabled": False,
                "status": "UNAVAILABLE",
                "error": str(_s4b_exc),
                "elements": [],
            }

        stage4c_structural = analyze_structural_consistency(
            image_shape=(img_bgr.shape[0], img_bgr.shape[1]) if (img_bgr is not None and not is_pdf) else (0, 0),
            document_category=doc_category,
            ocr_boxes=(doc.get("ocr_result") or {}).get("boxes") or [],
            element_detections=yolo_elements,
        )
        doc["stage4c_structural_forensics"] = stage4c_structural

        # Backward-compatible summary key (legacy Random Forest retired)
        doc["stage4c_result"] = {
            "model_loading_status": "STAGE4B_OPENCV_SKIMAGE_ACTIVE",
            "legacy_random_forest_retired": True,
            "elements_inspected": n_4b_eval,
            "details": f"Stage 4B OpenCV+scikit-image analyzed {n_4b_eval} localized element(s); Stage 4C structural status: {stage4c_structural.get('status', 'COMPLETED')}.",
            "structural_status": stage4c_structural.get("status", "COMPLETED"),
        }

        forensic_artifacts_meta: Dict[str, Any] = {"available": False, "artifacts": {}, "spatial_sources": [], "note": "Not generated."}
        if run_forensics and not is_pdf:
            forensics_data = self.forensic_analyzer.analyze(raw_bytes, doc.get("filename", ""))
            artifact_dir = FORENSICS_DIR / doc["id"]
            forensic_artifacts_meta = self.forensic_analyzer.generate_forensic_artifacts(raw_bytes, artifact_dir)
        elif run_forensics and is_pdf:
            forensics_data = self._analyze_pdf_structure(raw_bytes)
            unavailable_checks.append("image_raster_forensics")
            forensic_artifacts_meta["note"] = "Raster forensic visualizations are unavailable for PDF documents."
        else:
            forensics_data = {
                k: {"status": "NOT_EVALUATED", "details": "Forensic screening was disabled."}
                for k in ("resolution_analysis", "metadata_analysis", "ela_analysis", "noise_analysis", "chromatic_analysis", "edge_analysis", "copy_move_analysis")
            }

        doc["forensics_result"] = forensics_data

        # Acquisition-aware forensic reliability assessment (never suppresses genuine Stage 4A flags)
        from app.services.document_screening.document_acquisition_service import assess_document_acquisition
        from app.services.document_screening.forensic_evidence_reliability_service import build_forensic_reliability_report

        acquisition_info = assess_document_acquisition(
            raw_bytes=raw_bytes,
            filename=doc.get("filename", ""),
            mime_type=doc.get("mime_type", ""),
            img_bgr=img_bgr,
            is_pdf=is_pdf,
        )
        doc["acquisition_assessment"] = acquisition_info
        reliability_report = build_forensic_reliability_report(
            acquisition=acquisition_info,
            forensics_result=forensics_data,
            stage4a_result=stage4_result,
            stage4c_structural=stage4c_structural,
            document_category=doc_category,
        )
        doc["forensic_reliability"] = reliability_report

        # OCR post-processing & automatic targeted EasyOCR fallback when required fields are missing
        from app.services.document_screening.category_mapping import normalize_document_category
        from app.services.document_screening.ocr_postprocessing_service import (
            extract_structured_fields,
            run_targeted_easyocr_fallback,
        )

        canon_cat, _, _ = normalize_document_category(doc_category or doc.get("document_type"))
        ocr_engine_name = (doc.get("ocr_result") or {}).get("engine") or "PaddleOCR"
        ocr_post = extract_structured_fields(
            canonical_category=canon_cat,
            raw_text=str((doc.get("ocr_result") or {}).get("extracted_text") or ""),
            source_engine=str(ocr_engine_name),
        )
        if ocr_post.get("fallback_recommended") and img_bgr is not None and not is_pdf:
            ocr_post = run_targeted_easyocr_fallback(
                img_bgr=img_bgr,
                canonical_category=canon_cat,
                primary_post=ocr_post,
            )
        if isinstance(doc.get("ocr_result"), dict):
            doc["ocr_result"]["structured_fields"] = ocr_post["fields"]
            doc["ocr_result"]["normalized_text"] = ocr_post["normalized_text"]
            doc["ocr_result"]["missing_fields"] = ocr_post["missing_fields"]
            doc["ocr_result"]["fallback_recommended"] = ocr_post["fallback_recommended"]
            doc["ocr_result"]["fallback_executed"] = ocr_post.get("fallback_executed", False)
            doc["ocr_result"]["fallback_status"] = ocr_post.get("fallback_status")
            doc["ocr_result"]["fallback_recovered_fields"] = ocr_post.get("fallback_recovered_fields", [])

        # Single authoritative verification status label for frontend list & modal
        rel_lbl = reliability_report.get("overall_assessment_label")
        if rel_lbl == "Potential Manipulation Indicators":
            doc["verification_status_label"] = "Needs Verification"
        elif rel_lbl in ("No Indicators Flagged", "Needs Verification", "Insufficient Evidence"):
            doc["verification_status_label"] = rel_lbl
        else:
            doc["verification_status_label"] = "Needs Verification"

        doc["forensic_artifacts"] = {
            "available": forensic_artifacts_meta.get("available", False),
            "artifact_keys": list((forensic_artifacts_meta.get("artifacts") or {}).keys()),
            "spatial_sources": forensic_artifacts_meta.get("spatial_sources", []),
            "note": forensic_artifacts_meta.get("note", ""),
        }
        self._update_stage(
            doc,
            "authenticity_analysis",
            "COMPLETED",
            details=(
                f"Stage 4A/4B: {stage4_result.get('status')}; "
                f"Stage 4C RF: {doc['stage4c_result']['model_loading_status']}; "
                f"Forensic maps: {forensic_artifacts_meta.get('available', False)}."
            ),
            duration_ms=(time.perf_counter() - s_t0) * 1000.0,
        )

        # Stage 5: Information Validation & Consolidated Output
        s_t0 = time.perf_counter()
        self._update_stage(
            doc,
            "information_validation",
            "PROCESSING",
            details="Cross-checking extracted OCR text, document type, and localized elements.",
        )
        doc["validation_result"] = self._run_information_validation(
            doc_category=doc_category,
            claimed_type=doc.get("document_type", ""),
            ocr_result=doc["ocr_result"],
            sig_result=sig_result,
            logo_result=logo_result,
            stamp_result=stamp_result,
            patient_profile={"full_name": doc.get("patient_name")},
        )
        assessment: ScreeningAssessment = self.aggregation_engine.aggregate(
            forensic_results=forensics_data,
            signature_result=sig_result,
            stamp_result=stamp_result,
            ocr_result=doc["ocr_result"],
            document_type=doc_category,
            classification_result=doc.get("classification_result"),
            edgedoc_result=doc.get("edgedoc_result"),
            logo_result=logo_result,
            validation_result=doc["validation_result"],
        )

        doc["screening_status"] = assessment.status
        doc["assessment_result"] = assessment.assessment_result
        doc["assessment_explanation"] = assessment.assessment_explanation
        doc["evidence_table"] = assessment.evidence_table
        doc["authenticity_classification"] = assessment.status
        doc["tamper_risk"] = assessment.tamper_risk
        doc["authenticity_summary"] = assessment.summary
        doc["verification_status"] = assessment.status
        doc["document_integrity_screening_score"] = assessment.document_integrity_screening_score
        doc["score_interpretation"] = assessment.score_interpretation

        doc["authenticity_result"] = {
            "status": assessment.status,
            "screening_status": assessment.status,
            "assessment_result": assessment.assessment_result,
            "assessment_explanation": assessment.assessment_explanation,
            "evidence_table": assessment.evidence_table,
            "passed_checks": assessment.passed_checks,
            "suspicious_findings": assessment.suspicious_findings,
            "unevaluated_checks": assessment.unevaluated_checks,
            "authenticity_classification": assessment.status,
            "tamper_risk": assessment.tamper_risk,
            "tamper_risk_level": assessment.tamper_risk,
            "document_integrity_screening_score": assessment.document_integrity_screening_score,
            "score_interpretation": assessment.score_interpretation,
            "score_contributors": assessment.score_contributors,
            "reason": assessment.reason,
            "authenticity_summary": assessment.summary,
            "supporting_evidence": assessment.supporting_evidence,
            "confidence_assessment": assessment.confidence_assessment,
            "indicators": {
                k: v.get("metrics", {}) for k, v in forensics_data.items()
            },
            "unavailable_checks": unavailable_checks,
            "engine_version": "ofphil-docproc-v2.0",
            "disclaimer": assessment.disclaimer,
        }

        self._update_stage(
            doc,
            "information_validation",
            "COMPLETED",
            details=f"Verdict: {assessment.assessment_result}; Integrity Score: {assessment.document_integrity_screening_score:.1f}%.",
            duration_ms=(time.perf_counter() - s_t0) * 1000.0,
        )
        if doc.get("pipeline_progress"):
            doc["pipeline_progress"]["overall_status"] = "COMPLETED"
            doc["pipeline_progress"]["last_updated"] = _utc_now_iso()

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        doc["processing_state"] = {
            "job_id": job_id,
            "processing_status": "COMPLETED",
            "engine_version": "ofphil-docproc-v2.0",
            "started_at": doc["processing_state"].get("started_at") or _utc_now_iso(),
            "completed_at": _utc_now_iso(),
            "processing_time_ms": elapsed_ms,
            "unavailable_checks": unavailable_checks,
            "error_message": None,
        }
        doc["status"] = "COMPLETED"
        doc["processing_status"] = "COMPLETED"
        self._save_registry()
        return doc

    def _run_paddle_ocr(self, img_bgr: np.ndarray) -> Tuple[Optional[str], Optional[float], str, Optional[str], Optional[str]]:
        # Primary: isolated venv_paddle PaddleOCR subprocess bridge (avoids venv312 PyTorch/cuDNN DLL conflict)
        try:
            from app.services.paddleocr_bridge import run_paddleocr_full_document
            bridge_res = run_paddleocr_full_document(img_bgr, timeout_sec=90)
            if bridge_res.get("status") == "ok":
                raw_dets = bridge_res.get("detections") or []
                detections = [(d["poly"], d["text"], float(d["conf"])) for d in raw_dets if d.get("text")]
                confs = [d[2] for d in detections]
                avg_conf = round(sum(confs) / len(confs), 4) if confs else 0.0
                from app.services.ocr_reading_order import reconstruct_layout_aware_reading_order
                full_text = reconstruct_layout_aware_reading_order(detections)
                status = "COMPLETED" if full_text else "INSUFFICIENT_EVIDENCE"
                return full_text, avg_conf, status, None, "PaddleOCR"
            logger.warning(f"[OCR] Primary venv_paddle PaddleOCR bridge failed: {bridge_res.get('error')}; attempting EasyOCR fallback.")
        except Exception as exc:
            logger.warning(f"[OCR] Primary venv_paddle PaddleOCR bridge error ({type(exc).__name__}); attempting EasyOCR fallback.")

        try:
            import easyocr
            reader = easyocr.Reader(["en"], gpu=False, verbose=False, download_enabled=False)
            results = reader.readtext(img_bgr)
            if results:
                detections = [(r[0], r[1], float(r[2])) for r in results if r[1] and r[1].strip()]
                confs = [d[2] for d in detections]
                avg_conf = round(sum(confs) / len(confs), 4) if confs else 0.0
                from app.services.ocr_reading_order import reconstruct_layout_aware_reading_order
                full_text = reconstruct_layout_aware_reading_order(detections)
                logger.info(f"[OCR] EasyOCR fallback succeeded ({len(detections)} regions, avg_conf={avg_conf}).")
                return full_text, avg_conf, "COMPLETED", None, "EasyOCR"
        except Exception as exc:
            logger.error(f"[OCR] EasyOCR fallback failed ({type(exc).__name__}): {exc}")

        return None, None, "INSUFFICIENT_EVIDENCE", "Document text extraction engine unavailable or failed.", None

    def _screen_signatures_and_stamps(
        self, img_bgr: Optional[np.ndarray], is_pdf: bool
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        if is_pdf or img_bgr is None:
            unavailable_sig = {
                "status": "NOT_EVALUATED",
                "presence": False,
                "signature_status": "NOT_EVALUATED",
                "signatures_detected_count": 0,
                "regions": [],
                "engine_version": "YOLO11s",
                "details": "Direct raster screening unavailable for PDF format.",
                "disclaimer": "Signature presence detection only; does not establish signer identity or signature authenticity.",
            }
            unavailable_stamp = {
                "status": "NOT_EVALUATED",
                "presence": False,
                "stamp_status": "NOT_EVALUATED",
                "stamps_detected_count": 0,
                "regions": [],
                "engine_version": "YOLO11s",
                "details": "Direct raster screening unavailable for PDF format.",
                "disclaimer": "Stamp/seal screening only; does not establish official issuing authority legitimacy.",
            }
            return unavailable_sig, unavailable_stamp

        sig_boxes: List[Dict[str, Any]] = []
        stamp_boxes: List[Dict[str, Any]] = []

        if self._yolo_model is not None:
            try:
                results = self._yolo_model(img_bgr, imgsz=960, conf=0.45, iou=0.50, verbose=False)
                for r in results:
                    for b in r.boxes:
                        cls_name = self._yolo_model.names[int(b.cls[0])].upper()
                        conf = float(b.conf[0])
                        box = [int(v) for v in b.xyxy[0].tolist()]
                        if "SIGNATURE" in cls_name and conf >= 0.45:
                            sig_boxes.append({"label": "signature", "confidence": round(conf, 3), "box": box})
                        elif ("STAMP" in cls_name or "SEAL" in cls_name) and conf >= 0.45:
                            stamp_boxes.append({"label": "stamp_or_seal", "confidence": round(conf, 3), "box": box})
            except Exception:
                pass

        if not sig_boxes:
            sig_boxes = self._detect_ink_contours(img_bgr)

        sig_presence = len(sig_boxes) > 0
        sig_result = {
            "status": "PASSED" if sig_presence else "NOT_EVALUATED",
            "presence": sig_presence,
            "signature_status": "PRESENCE_DETECTED" if sig_presence else "NOT_DETECTED",
            "signatures_detected_count": len(sig_boxes),
            "regions": sig_boxes[:5],
            "engine_version": "YOLO11s-OFPHIL",
            "details": f"{len(sig_boxes)} signature region(s) detected." if sig_presence else "No candidate handwritten signature localized.",
            "disclaimer": "Signature presence detection only; does not establish signer identity or signature authenticity.",
        }

        stamp_presence = len(stamp_boxes) > 0
        stamp_result = {
            "status": "PASSED" if stamp_presence else "NOT_EVALUATED",
            "presence": stamp_presence,
            "stamp_status": "PRESENCE_DETECTED" if stamp_presence else "NOT_DETECTED",
            "stamps_detected_count": len(stamp_boxes),
            "regions": stamp_boxes[:5],
            "engine_version": "YOLO11s-OFPHIL",
            "details": f"{len(stamp_boxes)} stamp/seal region(s) detected." if stamp_presence else "No official stamp or seal localized.",
            "disclaimer": "Stamp/seal screening only; does not establish official issuing authority legitimacy.",
        }

        return sig_result, stamp_result

    def _detect_ink_contours(self, img_bgr: np.ndarray) -> List[Dict[str, Any]]:
        try:
            gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
            h, w = gray.shape
            if h < 60 or w < 60:
                return []
            roi_y = int(h * 0.50)
            roi = gray[roi_y:, :]
            _, thresh = cv2.threshold(roi, 180, 255, cv2.THRESH_BINARY_INV)
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 5))
            dilated = cv2.dilate(thresh, kernel, iterations=1)
            contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            regions = []
            for cnt in contours:
                x, y, cw, ch = cv2.boundingRect(cnt)
                area = cw * ch
                if 40 <= cw <= w * 0.7 and 12 <= ch <= h * 0.25 and area >= 600:
                    ink_ratio = float(np.count_nonzero(thresh[y : y + ch, x : x + cw])) / float(area)
                    if 0.03 <= ink_ratio <= 0.65:
                        regions.append({
                            "label": "candidate_signature_contour",
                            "confidence": 0.55,
                            "box": [int(x), int(roi_y + y), int(x + cw), int(roi_y + y + ch)],
                        })
            return regions
        except Exception:
            return []

    def _analyze_pdf_structure(self, raw_bytes: bytes) -> Dict[str, Any]:
        header_valid = raw_bytes.startswith(b"%PDF")
        eof_valid = b"%%EOF" in raw_bytes[-2048:]
        status = "PASSED" if (header_valid and eof_valid) else "SUSPICIOUS"
        return {
            "resolution_analysis": {"status": "PASSED", "details": "Vector PDF document payload."},
            "metadata_analysis": {
                "status": status,
                "details": "Standard PDF structure verified." if status == "PASSED" else "Malformed or corrupted PDF markers.",
                "metrics": {"header_valid": header_valid, "eof_valid": eof_valid},
            },
            "ela_analysis": {"status": "NOT_EVALUATED", "details": "ELA not applicable to direct PDF stream."},
            "noise_analysis": {"status": "NOT_EVALUATED", "details": "Noise analysis not applicable to direct PDF stream."},
            "chromatic_analysis": {"status": "NOT_EVALUATED", "details": "Chromatic analysis not applicable to direct PDF stream."},
            "edge_analysis": {"status": "NOT_EVALUATED", "details": "Edge analysis not applicable to direct PDF stream."},
            "copy_move_analysis": {"status": "NOT_EVALUATED", "details": "Raster CMFD not applicable to direct PDF stream."},
        }

    def _extract_structured_fields(self, text: str, document_type: str = "") -> Dict[str, Any]:
        return extract_essential_fields(text, document_type=document_type)

    def _run_information_validation(
        self,
        doc_category: str,
        claimed_type: str,
        ocr_result: Dict[str, Any],
        sig_result: Dict[str, Any],
        logo_result: Dict[str, Any],
        stamp_result: Dict[str, Any],
        patient_profile: Optional[Dict[str, Optional[str]]] = None,
    ) -> Dict[str, Any]:
        """Stage 5 — Rule-based cross-check via DocumentValidator.validate_structured()."""
        from app.services.document_screening.validation.document_validator import (
            DocumentValidator,
            STATUS_MISMATCHED,
        )

        extracted_fields: Dict[str, Optional[str]] = {}
        for f in (ocr_result.get("structured_fields") or []):
            if isinstance(f, dict) and f.get("label"):
                extracted_fields[str(f["label"])] = f.get("value")
        if not extracted_fields and isinstance(ocr_result.get("fields_detected"), dict):
            for k, v in ocr_result["fields_detected"].items():
                extracted_fields[str(k)] = str(v) if v is not None else None

        sig_present = bool(sig_result.get("presence"))
        stamp_present = bool(stamp_result.get("presence"))
        logo_present = bool(logo_result.get("presence"))
        detected_elements: List[str] = []
        if sig_present:
            detected_elements.append("SIGNATURE")
        if stamp_present:
            detected_elements.append("SEAL_OR_STAMP")
        if logo_present:
            detected_elements.append("LOGO")

        structured = DocumentValidator.validate_structured(
            submitted_category=claimed_type,
            detected_category=doc_category,
            extracted_fields=extracted_fields,
            patient_profile=patient_profile or {},
            detected_elements=detected_elements,
        )

        cat_check = structured["cross_checks"]["document_type_check"]
        if cat_check == STATUS_MISMATCHED:
            status = "DISCREPANCY"
            details = f"Submitted category '{claimed_type}' differs from detected category '{doc_category}'."
        elif structured["discrepancy_count"] > 0:
            status = "DISCREPANCY"
            details = f"{structured['discrepancy_count']} field discrepancy(ies) detected against registered patient information."
        elif structured["incomplete_count"] > 0:
            status = "PARTIAL"
            details = f"Partial validation ({structured['incomplete_count']} required field(s) or element(s) not extracted/missing)."
        else:
            status = "VALIDATED"
            details = "Extracted fields, document category, and expected visual elements are consistent."

        return {
            "status": status,
            "active_category": structured["active_category"],
            "cross_checks": structured["cross_checks"],
            "field_comparisons": structured["field_comparisons"],
            "discrepancy_count": structured["discrepancy_count"],
            "incomplete_count": structured["incomplete_count"],
            "disclaimer": structured["disclaimer"],
            "validated_information": {
                "document_category": doc_category,
                "fields_detected": ocr_result.get("fields_detected") or {},
                "signature_detected": sig_present,
                "logo_detected": logo_present,
                "stamp_seal_detected": stamp_present,
            },
            "details": details,
        }

    def record_manual_review(
        self,
        document_id: str,
        decision: str,
        review_notes: str,
        reviewer_id: str,
        reviewer_name: str,
    ) -> Dict[str, Any]:
        doc = self._records.get(document_id)
        if not doc:
            raise KeyError(f"Document {document_id} not found")

        normalized = decision.strip().upper()
        if normalized not in {"ACCEPTED", "REJECTED", "RESUBMISSION_REQUIRED"}:
            raise ValueError("Decision must be ACCEPTED, REJECTED, or RESUBMISSION_REQUIRED")

        reviewed_at = _utc_now_iso()
        review_record = {
            "review_decision": normalized,
            "review_notes": review_notes,
            "reviewer_id": reviewer_id,
            "reviewer_name": reviewer_name,
            "reviewed_at": reviewed_at,
        }
        doc["manual_review"] = review_record
        doc["verification_status"] = f"Manual Review: {normalized}"
        self._save_registry()
        return review_record

    def delete_document(
        self,
        document_id: str,
        deleted_by: str,
        role: str,
    ) -> Dict[str, Any]:
        doc = self._records.get(document_id)
        if not doc:
            raise KeyError(f"Document {document_id} not found")

        removed = self._records.pop(document_id)
        self._save_registry()
        db_store.documents[:] = [d for d in db_store.documents if d.get("id") != document_id]

        storage_path = Path(removed.get("storage_path") or "")
        if storage_path.exists():
            try:
                storage_path.unlink()
            except Exception:
                pass

        return {
            "document_id": document_id,
            "filename": removed.get("filename"),
            "patient_id": removed.get("patient_id"),
            "deleted_by": deleted_by,
            "deleted_role": role,
            "deleted_at": _utc_now_iso(),
            "sha256": removed.get("sha256_hash"),
        }

    def correct_document_category(
        self,
        document_id: str,
        new_category: str,
        corrected_by: str,
        reason: str = "",
        document_subtype: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Authorized category correction with immutable audit trail and Stage 5 validation recomputation.

        Never alters Stage 4A manipulation probability, SHA-256 hash, original file, or patient association.
        """
        from app.services.document_screening.category_mapping import (
            normalize_document_category,
            categories_match,
        )

        doc = self._records.get(document_id)
        if not doc:
            raise KeyError(f"Document {document_id} not found")

        canonical_key, display_name, inferred_subtype = normalize_document_category(new_category)
        if not canonical_key:
            raise ValueError(f"Unsupported document category: {new_category}")

        previous_category = doc.get("document_type") or doc.get("doc_type") or ""
        if "original_submitted_category" not in doc:
            doc["original_submitted_category"] = previous_category

        audit_list = doc.setdefault("category_correction_audit", [])
        audit_entry = {
            "previous_category": previous_category,
            "new_category": display_name,
            "canonical_category": canonical_key,
            "document_subtype": document_subtype or inferred_subtype,
            "corrected_by": corrected_by,
            "reason": reason or "Authorized category correction",
            "corrected_at": _utc_now_iso(),
        }
        audit_list.append(audit_entry)

        doc["document_type"] = display_name
        doc["canonical_category"] = canonical_key
        if document_subtype or inferred_subtype:
            doc["document_subtype"] = document_subtype or inferred_subtype

        # Recompute Stage 5 category validation without altering Stage 4A manipulation screening
        ai_cat = (doc.get("classification_result") or {}).get("category_name") or ""
        matched = categories_match(display_name, ai_cat)
        val = doc.setdefault("validation_result", {})
        cross = val.setdefault("cross_checks", {})
        has_extracted_text = bool(str((doc.get("ocr_result") or {}).get("extracted_text") or "").strip())
        cross["extract_text_check"] = "PASS" if has_extracted_text else "MISSING_TEXT"
        if matched is True:
            cross["document_type_check"] = "MATCHED"
            val["status"] = "VALIDATED" if has_extracted_text else "PARTIAL_VALIDATION"
            val["details"] = (
                f"Submitted category ({display_name}) matches AI-detected category ({ai_cat})."
                if has_extracted_text
                else f"Category matches ({display_name}), but extracted text is empty."
            )
        elif matched is False:
            cross["document_type_check"] = "MISMATCH"
            val["status"] = "DISCREPANCY"
            val["details"] = (
                f"Submitted category ({display_name}) differs from AI-detected category ({ai_cat})."
            )

        # Keep Stage 4A independent — never touch manipulation_probability or threshold
        self._save_registry()
        return {
            "document_id": document_id,
            "canonical_category": canonical_key,
            "document_type": display_name,
            "document_subtype": doc.get("document_subtype"),
            "validation_result": val,
            "audit_entry": audit_entry,
        }


document_authenticity_service = DocumentAuthenticityService()

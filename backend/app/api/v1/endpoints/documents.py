from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse

from app.core.audit import log_audit_event
from app.core.rbac import UserRole, get_current_authenticated_user, require_roles
from app.schemas.document_schemas import (
    DocumentOCRResultResponse,
    DocumentProcessRequest,
    DocumentProcessingStatusResponse,
    DocumentReviewRequest,
    DocumentReviewResponse,
    DocumentSignatureResultResponse,
    DocumentStampResultResponse,
    DocumentStandardReportResponse,
    DocumentVerificationResultResponse,
)
from app.schemas.schemas import DocumentItem
from app.services.document_authenticity_service import document_authenticity_service
from app.services.document_scan_service import (
    ALLOWED_SCAN_MIME_TYPES,
    MAX_SCAN_FILE_BYTES,
    process_scan_frame,
)
from app.services.document_screening.ocr.field_extractor import extract_essential_fields
from app.services.inquiry_service import inquiry_service
from app.services.mock_store import db_store

router = APIRouter(prefix="/documents", tags=["Document Authenticity API"])


@router.get("", response_model=List[DocumentItem])
def list_documents(
    patient_id: Optional[str] = Query(default=None),
    role: UserRole = Depends(require_roles([UserRole.ADMIN, UserRole.MSW, UserRole.RESEARCHER])),
):
    return document_authenticity_service.list_documents(patient_id=patient_id)


@router.post("/upload", response_model=DocumentItem, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    document_type: str = Form("Barangay Indigency Certificate"),
    patient_id: str = Form("M26-11-00001"),
    patient_name: str = Form("Juan Dela Cruz"),
    assessment_id: Optional[str] = Form(None),
    role: UserRole = Depends(require_roles([UserRole.ADMIN, UserRole.MSW])),
    x_user_id: str = Header(default="msw_lead"),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    content = await file.read()
    doc_item = document_authenticity_service.save_uploaded_document(
        filename=file.filename,
        content=content,
        content_type=file.content_type,
        document_type=document_type,
        patient_id=patient_id,
        patient_name=patient_name,
        assessment_id=assessment_id,
        uploaded_by=x_user_id,
    )

    log_audit_event(
        action="DOCUMENT_UPLOAD",
        actor_id=x_user_id,
        role=role.value,
        resource=f"patient_document:{doc_item['id']}",
        status="SUCCESS",
        details={
            "document_id": doc_item["id"],
            "patient_id": patient_id,
            "document_type": document_type,
            "sha256": doc_item["sha256_hash"],
            "file_size": doc_item["file_size_bytes"],
        },
    )
    try:
        target_msw = inquiry_service.resolve_msw_user_id(x_user_id if role == UserRole.MSW else "msw_lead")
        inquiry_service.create_msw_notification(
            recipient_user_id=target_msw,
            notification_type="DOCUMENT_UPLOADED",
            title=f"Supporting Document Uploaded ({patient_id})",
            message=f"{document_type} ({file.filename}) was uploaded for {patient_name} ({patient_id}).",
            target_destination=f"/patients/{patient_id}?tab=documents",
            related_patient_id=patient_id,
            related_assessment_id=assessment_id,
            dedup_key=f"DOC_UPLOAD:{doc_item['id']}:{target_msw}",
        )
    except Exception:
        pass
    return doc_item


@router.post("/scan/process-preview")
async def process_live_scan_preview(
    file: UploadFile = File(...),
    role: UserRole = Depends(require_roles([UserRole.ADMIN, UserRole.MSW])),
):
    """CPU-only OpenCV quality assessment and non-destructive perspective preview (retains no frames on disk)."""
    content_type = (file.content_type or "").lower().strip()
    if content_type and content_type not in ALLOWED_SCAN_MIME_TYPES:
        raise HTTPException(status_code=400, detail=f"Unsupported image type: {content_type}")
    content = await file.read()
    if len(content) > MAX_SCAN_FILE_BYTES:
        raise HTTPException(status_code=413, detail="Captured image exceeds 15 MB limit.")
    try:
        result = process_scan_frame(content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "quality": result["quality"],
        "provenance": result["provenance"],
        "quad_normalized": result["quad_normalized"],
        "derivative_preview_data_url": f"data:image/jpeg;base64,{result['derivative_preview_b64']}",
    }


@router.post("/scan/submit", response_model=DocumentItem, status_code=201)
async def submit_live_scanned_document(
    file: UploadFile = File(...),
    document_type: str = Form("Government ID"),
    patient_id: str = Form("M26-11-00001"),
    patient_name: str = Form("Juan Dela Cruz"),
    assessment_id: Optional[str] = Form(None),
    document_side: str = Form("single"),
    capture_mode: str = Form("manual"),
    linked_front_document_id: Optional[str] = Form(None),
    role: UserRole = Depends(require_roles([UserRole.ADMIN, UserRole.MSW])),
    x_user_id: str = Header(default="msw_lead"),
):
    """Persist unmodified original live-scanned capture (AES-256-GCM + SHA-256) with scan provenance."""
    content_type = (file.content_type or "image/jpeg").lower().strip()
    if content_type not in ALLOWED_SCAN_MIME_TYPES:
        raise HTTPException(status_code=400, detail=f"Unsupported image type: {content_type}")
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty scanned image.")
    if len(content) > MAX_SCAN_FILE_BYTES:
        raise HTTPException(status_code=413, detail="Captured image exceeds 15 MB limit.")

    try:
        scan_result = process_scan_frame(content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    side_norm = (document_side or "single").strip().lower()
    if side_norm not in {"single", "front", "back"}:
        side_norm = "single"
    safe_filename = file.filename or f"scan_{side_norm}.jpg"

    # Save UNMODIFIED original capture through existing AES-256-GCM + SHA-256 pipeline
    doc_item = document_authenticity_service.save_uploaded_document(
        filename=safe_filename,
        content=content,
        content_type=content_type,
        document_type=document_type,
        patient_id=patient_id,
        patient_name=patient_name,
        assessment_id=assessment_id,
        uploaded_by=x_user_id,
    )

    # Record scan provenance & side linkage without modifying original capture
    provenance = {
        **scan_result["provenance"],
        "document_side": side_norm,
        "capture_mode": (capture_mode or "manual").strip().lower(),
        "linked_front_document_id": linked_front_document_id,
        "quality_at_capture": scan_result["quality"],
    }
    try:
        stored_doc = document_authenticity_service.get_document(doc_item["id"])
        if stored_doc is not None:
            stored_doc["scan_provenance"] = provenance
            stored_doc["document_side"] = side_norm
            if linked_front_document_id:
                stored_doc["linked_front_document_id"] = linked_front_document_id
            if hasattr(document_authenticity_service, "_save_registry"):
                document_authenticity_service._save_registry()
    except Exception:
        pass

    log_audit_event(
        action="DOCUMENT_LIVE_SCAN_SUBMIT",
        actor_id=x_user_id,
        role=role.value,
        resource=f"patient_document:{doc_item['id']}",
        status="SUCCESS",
        details={
            "document_id": doc_item["id"],
            "document_type": document_type,
            "document_side": side_norm,
            "capture_mode": provenance["capture_mode"],
            "perspective_corrected": provenance["perspective_corrected"],
            "original_sha256": doc_item["sha256_hash"],
            "file_size": doc_item["file_size_bytes"],
        },
    )
    return doc_item


@router.get("/{document_id}")
def get_document_metadata(
    document_id: str,
    role: UserRole = Depends(require_roles([UserRole.ADMIN, UserRole.MSW])),
    x_user_id: str = Header(default="msw_lead"),
):
    doc = document_authenticity_service.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    log_audit_event(
        action="DOCUMENT_METADATA_READ",
        actor_id=x_user_id,
        role=role.value,
        resource=f"patient_document:{document_id}",
        status="SUCCESS",
        details={"patient_id": doc.get("patient_id")},
    )
    return doc


@router.get("/{document_id}/download")
def download_original_document(
    document_id: str,
    patient_id: Optional[str] = Query(default=None),
    inline: bool = Query(default=False),
    auth_user: Dict[str, Any] = Depends(get_current_authenticated_user),
):
    role_norm = str(auth_user.get("role") or "").strip().lower()
    actor_pid = str(auth_user.get("sub") or "").strip().upper()
    if role_norm not in {UserRole.ADMIN.value, UserRole.MSW.value, UserRole.PATIENT.value}:
        raise HTTPException(
            status_code=403,
            detail=f"Access forbidden: requires one of ['admin', 'msw', 'patient'], user has role '{role_norm}'",
        )
    doc = document_authenticity_service.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if role_norm == UserRole.PATIENT.value:
        doc_pid = str(doc.get("patient_id") or "").strip().upper()
        if not actor_pid or doc_pid != actor_pid:
            raise HTTPException(
                status_code=403,
                detail="Access denied: Patients can only view or download their own supporting documents.",
            )
    if patient_id and str(doc.get("patient_id") or "").strip().upper() != patient_id.strip().upper():
        raise HTTPException(
            status_code=403,
            detail="Access denied: Document belongs to another patient record.",
        )
    integrity = document_authenticity_service.verify_document_integrity(document_id)
    if integrity["status"] == "FILE_MISSING":
        raise HTTPException(status_code=404, detail="Original document file not found in secure storage")
    if not integrity["verified"]:
        raise HTTPException(
            status_code=409,
            detail="Document integrity verification failed: SHA-256 hash mismatch.",
        )
    storage_path = Path(doc.get("storage_path", ""))

    log_audit_event(
        action="DOCUMENT_PREVIEW" if inline else "DOCUMENT_DOWNLOAD",
        actor_id=actor_pid,
        role=role_norm,
        resource=f"patient_document:{document_id}",
        status="SUCCESS",
        details={"patient_id": doc.get("patient_id"), "sha256": doc.get("sha256_hash")},
    )
    if doc.get("file_encrypted") or str(storage_path).endswith(".enc"):
        from fastapi import Response
        plain_bytes = document_authenticity_service.read_document_bytes(document_id)
        disp = "inline" if inline else "attachment"
        return Response(
            content=plain_bytes,
            media_type=doc.get("mime_type", "application/octet-stream"),
            headers={"Content-Disposition": f'{disp}; filename="{doc.get("filename", "document")}"'},
        )
    return FileResponse(
        path=str(storage_path),
        filename=doc.get("filename", "document"),
        media_type=doc.get("mime_type", "application/octet-stream"),
        content_disposition_type="inline" if inline else "attachment",
    )


@router.patch("/{document_id}/category")
def correct_document_category(
    document_id: str,
    payload: Dict[str, Any],
    role: UserRole = Depends(require_roles([UserRole.ADMIN, UserRole.MSW, UserRole.NURSE])),
    x_user_id: Optional[str] = Header(default="msw_caseworker"),
):
    """Authorized document category correction with audit history and Stage 5 validation recomputation."""
    new_category = str(payload.get("category") or payload.get("document_type") or "").strip()
    if not new_category:
        raise HTTPException(status_code=400, detail="Missing 'category' field.")
    try:
        res = document_authenticity_service.correct_document_category(
            document_id=document_id,
            new_category=new_category,
            corrected_by=x_user_id or role.value,
            reason=str(payload.get("reason") or ""),
            document_subtype=payload.get("document_subtype"),
        )
        log_audit_event(
            action="DOCUMENT_CATEGORY_CORRECTED",
            actor_id=x_user_id or role.value,
            role=role.value,
            resource=f"patient_document:{document_id}",
            status="SUCCESS",
            details=res["audit_entry"],
        )
        return res
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Document {document_id} not found")
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))


@router.post("/{document_id}/process", response_model=DocumentProcessingStatusResponse)
def process_document(
    document_id: str,
    background_tasks: BackgroundTasks,
    payload: DocumentProcessRequest = DocumentProcessRequest(),
    role: UserRole = Depends(require_roles([UserRole.ADMIN, UserRole.MSW])),
    x_user_id: str = Header(default="msw_lead"),
):
    doc = document_authenticity_service.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Prevent concurrent duplicate processing requests
    current_proc_status = (doc.get("processing_state") or {}).get("processing_status")
    if current_proc_status == "PROCESSING":
        return DocumentProcessingStatusResponse(
            document_id=document_id,
            job_id=(doc.get("processing_state") or {}).get("job_id"),
            processing_status="PROCESSING",
            engine_version="ofphil-docproc-v2.0",
        )

    state = document_authenticity_service.queue_processing(
        document_id=document_id,
        assessment_id=payload.assessment_id,
    )
    background_tasks.add_task(
        document_authenticity_service.run_processing_pipeline,
        document_id=document_id,
        ocr_engine=payload.ocr_engine,
        run_forensics=payload.run_forensics,
        run_signature_detection=payload.run_signature_detection,
    )

    log_audit_event(
        action="DOCUMENT_PROCESSING_QUEUED",
        actor_id=x_user_id,
        role=role.value,
        resource=f"patient_document:{document_id}",
        status="SUCCESS",
        details={"job_id": state["job_id"], "ocr_engine": payload.ocr_engine},
    )
    return DocumentProcessingStatusResponse(document_id=document_id, **state)


@router.get("/{document_id}/status", response_model=DocumentProcessingStatusResponse)
@router.get("/{document_id}/processing-status", response_model=DocumentProcessingStatusResponse)
def get_processing_status(
    document_id: str,
    role: UserRole = Depends(require_roles([UserRole.ADMIN, UserRole.MSW])),
):
    doc = document_authenticity_service.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    state = doc.get("processing_state") or {
        "job_id": "none",
        "processing_status": "UPLOADED",
        "engine_version": "ofphil-docproc-v2.0",
    }
    return DocumentProcessingStatusResponse(document_id=document_id, **state)


@router.get("/{document_id}/progress")
def get_pipeline_progress(
    document_id: str,
    role: UserRole = Depends(require_roles([UserRole.ADMIN, UserRole.MSW])),
):
    doc = document_authenticity_service.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return {
        "document_id": document_id,
        "processing_state": doc.get("processing_state") or {"processing_status": "UPLOADED"},
        "pipeline_progress": doc.get("pipeline_progress"),
        "edgedoc_result": doc.get("edgedoc_result"),
        "forensic_artifacts": doc.get("forensic_artifacts"),
    }


@router.get("/{document_id}/artifacts/{artifact_name}")
def get_forensic_artifact(
    document_id: str,
    artifact_name: str,
    x_user_role: str = Header(default="msw"),
):
    role_norm = (x_user_role or "msw").strip().lower()
    if role_norm not in {UserRole.ADMIN.value, UserRole.MSW.value}:
        raise HTTPException(status_code=403, detail="Access forbidden")
    artifact_aliases = {
        "annotated_signatures": "signature_annotated",
        "annotated_stamps": "stamp_annotated",
        "annotated_logos": "logo_annotated",
    }
    resolved_name = artifact_aliases.get(artifact_name, artifact_name)
    allowed = {
        "ela", "laplacian", "orb_copy_move", "edge_gradient",
        "anomaly_heatmap", "anomaly_overlay",
        "signature_annotated", "stamp_annotated", "logo_annotated",
        "signature_crop_1", "signature_crop_2", "signature_crop_3", "signature_crop_4", "signature_crop_5",
        "signature_stroke_1", "signature_stroke_2", "signature_stroke_3", "signature_stroke_4", "signature_stroke_5",
        "stamp_crop_1", "stamp_crop_2", "stamp_crop_3", "stamp_crop_4", "stamp_crop_5",
        "logo_crop_1", "logo_crop_2", "logo_crop_3", "logo_crop_4", "logo_crop_5",
    }
    if resolved_name not in allowed:
        raise HTTPException(status_code=400, detail="Unsupported artifact name")
    from app.services.document_authenticity_service import FORENSICS_DIR
    artifact_path = FORENSICS_DIR / document_id / f"{resolved_name}.png"
    if not artifact_path.exists():
        raise HTTPException(status_code=404, detail="Forensic artifact not generated for this document")
    return FileResponse(path=str(artifact_path), media_type="image/png", content_disposition_type="inline")


@router.get("/{document_id}/ocr", response_model=DocumentOCRResultResponse)
@router.get("/{document_id}/ocr-results", response_model=DocumentOCRResultResponse)
def get_ocr_results(
    document_id: str,
    role: UserRole = Depends(require_roles([UserRole.ADMIN, UserRole.MSW])),
):
    doc = document_authenticity_service.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    state = doc.get("processing_state") or {}
    ocr = doc.get("ocr_result") or {}
    raw_text = ocr.get("extracted_text") or doc.get("extracted_text")
    stored_fields = dict(ocr.get("fields_detected") or {})
    if raw_text and not all(k in stored_fields for k in ("name", "address", "purpose")):
        parsed = extract_essential_fields(raw_text, document_type=doc.get("document_type", ""))
        for k, v in parsed.items():
            if k not in stored_fields or not stored_fields[k]:
                stored_fields[k] = v
    return DocumentOCRResultResponse(
        document_id=document_id,
        job_id=state.get("job_id"),
        processing_status=state.get("processing_status", "UPLOADED"),
        status=ocr.get("status", "NOT_EVALUATED"),
        engine_used=ocr.get("engine_used", "PaddleOCR PP-OCRv6"),
        engine_version=ocr.get("engine_version", "ppocr-v6"),
        extracted_text=raw_text,
        confidence_score=ocr.get("confidence_score"),
        fields_detected=stored_fields,
        missing_information=ocr.get("missing_information", []),
        unavailable_reason=ocr.get("unavailable_reason"),
    )


@router.get("/{document_id}/signature-results", response_model=DocumentSignatureResultResponse)
def get_signature_results(
    document_id: str,
    role: UserRole = Depends(require_roles([UserRole.ADMIN, UserRole.MSW])),
):
    doc = document_authenticity_service.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    state = doc.get("processing_state") or {}
    sig = doc.get("signature_result") or {}
    return DocumentSignatureResultResponse(
        document_id=document_id,
        job_id=state.get("job_id"),
        status=sig.get("status", "NOT_EVALUATED"),
        presence=sig.get("presence", False),
        signature_status=sig.get("signature_status", "NOT_EVALUATED"),
        signatures_detected_count=sig.get("signatures_detected_count", 0),
        regions=sig.get("regions", []),
        engine_version=sig.get("engine_version", "YOLO11s-OFPHIL"),
        details=sig.get("details"),
        disclaimer=sig.get("disclaimer", "Signature presence detection only; does not establish signer identity or signature authenticity."),
    )


@router.get("/{document_id}/stamp-results", response_model=DocumentStampResultResponse)
def get_stamp_results(
    document_id: str,
    role: UserRole = Depends(require_roles([UserRole.ADMIN, UserRole.MSW])),
):
    doc = document_authenticity_service.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    state = doc.get("processing_state") or {}
    stamp = doc.get("stamp_result") or {}
    return DocumentStampResultResponse(
        document_id=document_id,
        job_id=state.get("job_id"),
        status=stamp.get("status", "NOT_EVALUATED"),
        presence=stamp.get("presence", False),
        stamp_status=stamp.get("stamp_status", "NOT_EVALUATED"),
        stamps_detected_count=stamp.get("stamps_detected_count", 0),
        regions=stamp.get("regions", []),
        engine_version=stamp.get("engine_version", "YOLO11s-OFPHIL"),
        details=stamp.get("details"),
        disclaimer=stamp.get("disclaimer", "Stamp/seal screening only; does not establish official issuing authority legitimacy."),
    )


@router.get("/{document_id}/verification", response_model=DocumentVerificationResultResponse)
@router.get("/{document_id}/authenticity-results", response_model=DocumentVerificationResultResponse)
def get_verification_results(
    document_id: str,
    role: UserRole = Depends(require_roles([UserRole.ADMIN, UserRole.MSW])),
):
    doc = document_authenticity_service.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    state = doc.get("processing_state") or {}
    auth = doc.get("authenticity_result") or {}
    forensics = doc.get("forensics_result") or {}
    screening_status = auth.get("status") or doc.get("screening_status") or "NEEDS_VERIFICATION"
    tamper_risk = auth.get("tamper_risk") or doc.get("tamper_risk") or "UNDETERMINED"

    return DocumentVerificationResultResponse(
        document_id=document_id,
        job_id=state.get("job_id"),
        processing_status=state.get("processing_status", "UPLOADED"),
        document_type=doc.get("document_type", "general"),
        sha256=doc.get("sha256_hash", ""),
        status=screening_status,
        screening_status=screening_status,
        authenticity_classification=screening_status,
        tamper_risk=tamper_risk,
        tamper_risk_level=tamper_risk,
        reason=auth.get("reason") or "Evidence-based multi-factor forensic screening.",
        authenticity_summary=auth.get("authenticity_summary") or doc.get("authenticity_summary") or "Screening complete.",
        supporting_evidence=auth.get("supporting_evidence", []),
        confidence_assessment=auth.get("confidence_assessment", "MODERATE"),
        indicators=auth.get("indicators", {}),
        checks=forensics,
        unavailable_checks=auth.get("unavailable_checks", []),
        engine_version=auth.get("engine_version", "ofphil-docproc-v2.0"),
        disclaimer=auth.get("disclaimer", "Automated forensic screening provides evidence of integrity or anomalies."),
    )


@router.get("/{document_id}/report", response_model=DocumentStandardReportResponse)
def get_standard_report(
    document_id: str,
    role: UserRole = Depends(require_roles([UserRole.ADMIN, UserRole.MSW])),
):
    doc = document_authenticity_service.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    state = doc.get("processing_state") or {}
    auth = doc.get("authenticity_result") or {}
    forensics = doc.get("forensics_result") or {}
    sig = doc.get("signature_result") or {}
    stamp = doc.get("stamp_result") or {}
    ocr = doc.get("ocr_result") or {}
    review = doc.get("manual_review") or {"status": "PENDING_MSW_REVIEW"}

    checks_summary = {
        "ela": forensics.get("ela_analysis", {"status": "NOT_EVALUATED"}),
        "noise_analysis": forensics.get("noise_analysis", {"status": "NOT_EVALUATED"}),
        "chromatic_analysis": forensics.get("chromatic_analysis", {"status": "NOT_EVALUATED"}),
        "edge_analysis": forensics.get("edge_analysis", {"status": "NOT_EVALUATED"}),
        "copy_move": forensics.get("copy_move_analysis", {"status": "NOT_EVALUATED"}),
        "metadata": forensics.get("metadata_analysis", {"status": "NOT_EVALUATED"}),
        "resolution": forensics.get("resolution_analysis", {"status": "NOT_EVALUATED"}),
        "signature": {
            "status": sig.get("status", "NOT_EVALUATED"),
            "presence": sig.get("presence", False),
            "signature_status": sig.get("signature_status", "NOT_EVALUATED"),
            "authenticity": "NOT_EVALUATED",
            "details": sig.get("details"),
        },
        "stamp_seal": {
            "status": stamp.get("status", "NOT_EVALUATED"),
            "presence": stamp.get("presence", False),
            "stamp_status": stamp.get("stamp_status", "NOT_EVALUATED"),
            "legitimacy": "NOT_EVALUATED",
            "details": stamp.get("details"),
        },
        "ocr": {
            "status": ocr.get("status", "NOT_EVALUATED"),
            "engine": ocr.get("engine_used", "PaddleOCR PP-OCRv6"),
            "confidence": ocr.get("confidence_score"),
        },
    }

    return DocumentStandardReportResponse(
        document_id=document_id,
        processing_status=state.get("processing_status", "UPLOADED"),
        document_type=doc.get("document_type", "general"),
        sha256=doc.get("sha256_hash", ""),
        verification={
            "status": auth.get("status") or doc.get("screening_status") or "NEEDS_VERIFICATION",
            "tamper_risk": auth.get("tamper_risk") or doc.get("tamper_risk") or "UNDETERMINED",
            "reason": auth.get("reason", "Forensic evidence screening."),
            "summary": auth.get("authenticity_summary", ""),
            "supporting_evidence": auth.get("supporting_evidence", []),
        },
        checks=checks_summary,
        review=review,
    )


@router.post("/{document_id}/review", response_model=DocumentReviewResponse)
def review_document(
    document_id: str,
    payload: DocumentReviewRequest,
    role: UserRole = Depends(require_roles([UserRole.ADMIN, UserRole.MSW])),
    x_user_id: str = Header(default="msw_lead"),
):
    try:
        review = document_authenticity_service.record_manual_review(
            document_id=document_id,
            decision=payload.decision,
            review_notes=payload.review_notes,
            reviewer_id=x_user_id,
            reviewer_name=payload.reviewer_name or x_user_id,
        )
    except KeyError:
        raise HTTPException(status_code=404, detail="Document not found")
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    log_audit_event(
        action="DOCUMENT_MANUAL_REVIEW",
        actor_id=x_user_id,
        role=role.value,
        resource=f"patient_document:{document_id}",
        status="SUCCESS",
        details={
            "decision": review["review_decision"],
            "reviewed_at": review["reviewed_at"],
        },
    )
    return DocumentReviewResponse(document_id=document_id, **review)


@router.delete("/{doc_id}")
def delete_document(
    doc_id: str,
    role: UserRole = Depends(require_roles([UserRole.ADMIN, UserRole.MSW])),
    x_user_id: str = Header(default="msw_lead"),
):
    try:
        result = document_authenticity_service.delete_document(
            document_id=doc_id,
            deleted_by=x_user_id,
            role=role.value,
        )
        log_audit_event(
            action="DOCUMENT_DELETE",
            actor_id=x_user_id,
            role=role.value,
            resource=f"patient_document:{doc_id}",
            status="SUCCESS",
            details={
                "document_id": doc_id,
                "patient_id": result["patient_id"],
                "filename": result["filename"],
                "sha256": result["sha256"],
            },
        )
        return {
            "status": "success",
            "message": f"Document {doc_id} ({result['filename']}) deleted successfully.",
            "audit_record": result,
        }
    except KeyError:
        raise HTTPException(status_code=404, detail="Document not found")


@router.delete("")
def clear_all_documents(
    role: UserRole = Depends(require_roles([UserRole.ADMIN])),
    x_user_id: str = Header(default="admin_lead"),
):
    count = len(document_authenticity_service._records)
    document_authenticity_service._records.clear()
    document_authenticity_service._save_registry()
    db_store.documents.clear()

    log_audit_event(
        action="ALL_DOCUMENTS_CLEARED",
        actor_id=x_user_id,
        role=role.value,
        resource="patient_documents:all",
        status="SUCCESS",
        details={"cleared_count": count},
    )
    return {"status": "success", "message": f"All {count} documents cleared successfully."}


_automated_p1_pipeline = None


def _get_automated_pipeline():
    global _automated_p1_pipeline
    if _automated_p1_pipeline is None:
        from app.services.document_screening.automated_pipeline import AutomatedDocumentAuthenticityPipeline
        _automated_p1_pipeline = AutomatedDocumentAuthenticityPipeline(enable_ocr=True)
    return _automated_p1_pipeline


@router.post("/automated-screen")
async def automated_screen_document(
    file: UploadFile = File(...),
    document_id: Optional[str] = Form(None),
    expected_patient_name: str = Form(""),
    role: UserRole = Depends(require_roles([UserRole.ADMIN, UserRole.MSW, UserRole.RESEARCHER])),
    x_user_id: str = Header(default="msw_lead"),
):
    """
    Pipeline 1 — Fully Automated Document Authenticity Assessment endpoint.
    Operates end-to-end without manual review, manual cropping, or reference specimens.
    """
    import tempfile

    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    suffix = Path(file.filename).suffix or ".jpg"
    content = await file.read()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)

    try:
        pipeline = _get_automated_pipeline()
        report = pipeline.assess_document(
            image_path=tmp_path,
            document_id=document_id or Path(file.filename).stem,
            expected_patient_name=expected_patient_name,
        )
        log_audit_event(
            action="DOCUMENT_AUTOMATED_SCREEN",
            actor_id=x_user_id,
            role=role.value,
            resource=f"patient_document:{report['document_id']}",
            status="SUCCESS",
            details={
                "assessment_id": report["assessment_id"],
                "classification": report["decision"]["classification"],
                "aggregate_risk_score": report["decision"]["aggregate_risk_score"],
            },
        )
        return report
    finally:
        tmp_path.unlink(missing_ok=True)


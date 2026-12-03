"""FastAPI router for the OFPHIL Document Annotator V2."""

from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.services import annotator_service as svc

router = APIRouter(prefix="/annotator", tags=["Annotator"])
annotations_router = APIRouter(prefix="/annotations", tags=["Annotations V3"])


class LabelsPayload(BaseModel):
    labels: List[str]


class BoxTypesPayload(BaseModel):
    box_types: List[Dict[str, str]]


class SaveBoxesPayload(BaseModel):
    file_name: str
    relative_path: str = ""
    boxes: List[Dict[str, Any]] = Field(default_factory=list)
    export_csv: bool = True
    export_ocr: bool = True
    export_img: Optional[bool] = None
    render_jpg: Optional[bool] = None


class AiDetectPayload(BaseModel):
    relative_path: str
    active_label: str = "auto_detected"


class OcrExtractBoxPayload(BaseModel):
    relative_path: str
    x: float
    y: float
    w: float
    h: float


class CopyCounterpartPayload(BaseModel):
    boxes: List[Dict[str, Any]] = Field(default_factory=list)
    source_width: float = 1
    source_height: float = 1
    target_width: float = 1
    target_height: float = 1


class BatchCopyCounterpartPayload(BaseModel):
    category: str
    direction: str = "physical_to_scan"
    overwrite: bool = False
    export_img: bool = True


class SaveImageMetadataPayload(BaseModel):
    image_filename: str
    image_path: str
    document_type: str = ""
    image_quality_label: str = ""
    authenticity_label: str = ""
    verification_status: str = ""
    annotator: str = ""
    notes: str = ""


@router.get("/labels")
def get_labels():
    return {"labels": svc.load_json_list(svc.LABELS_CONFIG, svc.DEFAULT_LABELS)}


@router.post("/labels")
def save_labels(payload: LabelsPayload):
    svc.save_json_list(svc.LABELS_CONFIG, payload.labels)
    return {"status": "ok", "labels": payload.labels}


@router.get("/box_types")
def get_box_types():
    return {"box_types": svc.load_json_list(svc.BOX_TYPES_CONFIG, svc.DEFAULT_BOX_TYPES)}


@router.post("/box_types")
def save_box_types(payload: BoxTypesPayload):
    svc.save_json_list(svc.BOX_TYPES_CONFIG, payload.box_types)
    return {"status": "ok", "box_types": payload.box_types}


@router.get("/categories")
def get_categories():
    return {"categories": svc.list_categories()}


@router.post("/upload")
async def upload_image(
    file: UploadFile = File(...),
    category: str = Form("authentic/certificate_of_indigency"),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded.")
    contents = await file.read()
    return svc.upload_image(file_bytes=contents, filename=file.filename, category=category)


@router.get("/images")
def list_images(category: Optional[str] = Query(default=None)):
    return svc.list_images(category=category)


@router.get("/image_file")
def get_image_file(path: str = Query(...)):
    resolved = svc.safe_resolve_under(svc.DOC_DIR, path)
    if not resolved.exists() or not resolved.is_file() or resolved.suffix.lower() not in svc.ALLOWED_IMAGE_EXTS:
        raise HTTPException(status_code=404, detail="Image file not found.")
    return FileResponse(str(resolved))


@router.get("/boxes")
def get_boxes(file_name: str = Query(...)):
    return svc.get_boxes(file_name=file_name)


@router.post("/boxes")
def save_boxes(payload: SaveBoxesPayload):
    file_name = payload.file_name.strip()
    if not file_name:
        raise HTTPException(status_code=400, detail="Missing 'file_name'.")
    export_img = payload.export_img if payload.export_img is not None else (
        payload.render_jpg if payload.render_jpg is not None else True
    )
    return svc.save_boxes(
        file_name=file_name,
        rel_path=payload.relative_path.strip(),
        boxes=payload.boxes,
        export_csv=payload.export_csv,
        export_ocr=payload.export_ocr,
        export_img=export_img,
    )


@router.post("/ai_detect_boxes")
def ai_detect_boxes(payload: AiDetectPayload):
    rel_path = payload.relative_path.strip()
    if not rel_path:
        raise HTTPException(status_code=400, detail="Missing 'relative_path'.")
    return svc.ai_detect_boxes(rel_path=rel_path, active_label=payload.active_label)


@router.post("/ocr_extract_box")
def ocr_extract_box(payload: OcrExtractBoxPayload):
    rel_path = payload.relative_path.strip()
    if not rel_path:
        raise HTTPException(status_code=400, detail="Missing 'relative_path'.")
    return svc.ocr_extract_box(
        rel_path=rel_path,
        x=payload.x,
        y=payload.y,
        w=payload.w,
        h=payload.h,
    )


@router.get("/counterpart_info")
def get_counterpart_info(path: str = Query(...)):
    return svc.get_counterpart_info(rel_path=path)


@router.post("/copy_counterpart_boxes")
def copy_counterpart_boxes(payload: CopyCounterpartPayload):
    return svc.copy_counterpart_boxes(
        source_boxes=payload.boxes,
        source_width=payload.source_width,
        source_height=payload.source_height,
        target_width=payload.target_width,
        target_height=payload.target_height,
    )


@router.get("/batch_counterpart_summary")
def get_batch_counterpart_summary(
    category: str = Query(...),
    direction: str = Query(default="physical_to_scan"),
):
    return svc.get_batch_counterpart_summary(category=category, direction=direction)


@router.post("/batch_copy_counterparts")
def batch_copy_counterparts(payload: BatchCopyCounterpartPayload):
    return svc.batch_copy_counterparts(
        category=payload.category.strip(),
        direction=payload.direction.strip(),
        overwrite=payload.overwrite,
        export_img=payload.export_img,
    )


@router.get("/image_metadata")
def get_image_metadata(
    file_name: str = Query(...),
    path: str = Query(default=""),
):
    return svc.get_image_metadata(file_name=file_name, rel_path=path)


@router.post("/image_metadata")
def save_image_metadata(payload: SaveImageMetadataPayload):
    return svc.save_image_metadata(
        file_name=payload.image_filename,
        rel_path=payload.image_path,
        document_type=payload.document_type,
        image_quality_label=payload.image_quality_label,
        authenticity_label=payload.authenticity_label,
        verification_status=payload.verification_status,
        annotator=payload.annotator,
        notes=payload.notes,
    )


@router.get("/image_metadata/summary")
def get_image_metadata_summary():
    return svc.validate_image_metadata_csv(include_dataset_images=True)


@router.get("/image_metadata/export")
def export_image_metadata_csv():
    csv_path = svc.ensure_image_metadata_csv()
    return FileResponse(
        str(csv_path),
        media_type="text/csv",
        filename="image_quality_authenticity_annotations.csv",
    )


@router.post("/image_metadata/import")
async def import_image_metadata_csv(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No CSV file uploaded.")
    contents = await file.read()
    return svc.import_image_metadata_csv(csv_bytes=contents)


class CropPreviewPayload(BaseModel):
    relative_path: str
    polygon_points: Optional[List[List[float]]] = None
    x: Optional[float] = None
    y: Optional[float] = None
    w: Optional[float] = None
    h: Optional[float] = None
    rotation_angle: float = 0.0


class OverlapAuditPayload(BaseModel):
    boxes: List[Dict[str, Any]] = Field(default_factory=list)
    iou_threshold: float = 0.20


@router.post("/crop_preview")
def get_polygon_crop_preview(payload: CropPreviewPayload):
    """Extract a deskewed rectangular crop preview using OpenCV warpPerspective."""
    import cv2
    from app.services import polygon_crop_utils as pcu

    img_path = svc.safe_resolve_under(svc.DOC_DIR, payload.relative_path)
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    img_bgr = cv2.imread(str(img_path))
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Unable to read image.")

    if payload.polygon_points and len(payload.polygon_points) == 4:
        pts = payload.polygon_points
    elif None not in (payload.x, payload.y, payload.w, payload.h):
        pts = pcu.rect_to_polygon(payload.x, payload.y, payload.w, payload.h, payload.rotation_angle)
    else:
        raise HTTPException(status_code=400, detail="Provide either 4 polygon_points or x,y,w,h.")

    warped = pcu.warp_polygon_crop(img_bgr, pts, pad_px=2)
    return {
        "status": "ok",
        "crop_base64": pcu.encode_crop_png_base64(warped),
        "crop_width": int(warped.shape[1]),
        "crop_height": int(warped.shape[0]),
        "ordered_polygon": pcu.order_quad_points(pts).tolist(),
        "backward_compat_bbox": pcu.polygon_to_bbox(pts),
    }


@router.post("/audit_overlaps")
def audit_box_overlaps(payload: OverlapAuditPayload):
    """Flag overlapping annotations without overwriting verified transcriptions."""
    from app.services import polygon_crop_utils as pcu

    flagged = pcu.flag_overlapping_boxes(payload.boxes, iou_threshold=payload.iou_threshold)
    n_flagged = sum(1 for b in flagged if b.get("overlap_flagged"))
    return {"status": "ok", "flagged_count": n_flagged, "boxes": flagged}


class SegmentSignaturePayload(BaseModel):
    relative_path: str
    polygon_points: Optional[List[List[float]]] = None
    x: Optional[float] = None
    y: Optional[float] = None
    w: Optional[float] = None
    h: Optional[float] = None
    rotation_angle: float = 0.0
    auto_clean: bool = True
    printed_boxes: Optional[List[Dict[str, float]]] = None


class RecomputeMaskPayload(BaseModel):
    relative_path: str
    mask_png_b64: str
    polygon_points: Optional[List[List[float]]] = None
    x: Optional[float] = None
    y: Optional[float] = None
    w: Optional[float] = None
    h: Optional[float] = None
    rotation_angle: float = 0.0
    printed_boxes: Optional[List[Dict[str, float]]] = None


class SaveSignatureMaskPayload(BaseModel):
    file_name: str
    relative_path: str
    box_index: int = 0
    mask_png_b64: str
    x: float
    y: float
    w: float
    h: float
    rotation_angle: float = 0.0
    polygon_points: Optional[List[List[float]]] = None
    verification_status: str = "VERIFIED"
    capture_metadata: str = "original"


@router.post("/v3/segment_signature")
def v3_segment_signature(payload: SegmentSignaturePayload):
    """Run local OpenCV pixel-level signature segmentation, skeletonization, and stroke feature extraction."""
    from app.services import polygon_crop_utils as pcu
    from app.services import signature_segmentation_service as sig_svc

    img_path = svc.safe_resolve_under(svc.DOC_DIR, payload.relative_path)
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    img_bgr = sig_svc.load_image_cached(img_path)
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Unable to read image.")

    if payload.polygon_points and len(payload.polygon_points) == 4:
        pts = payload.polygon_points
        bx, by, _, _ = pcu.polygon_to_bbox(pts)
    elif None not in (payload.x, payload.y, payload.w, payload.h):
        pts = pcu.rect_to_polygon(payload.x, payload.y, payload.w, payload.h, payload.rotation_angle)
        bx, by = payload.x, payload.y
    else:
        raise HTTPException(status_code=400, detail="Provide either 4 polygon_points or x,y,w,h.")

    printed_rel = []
    for pb in (payload.printed_boxes or []):
        px1 = int(round(pb.get("x", 0) - bx + 4))
        py1 = int(round(pb.get("y", 0) - by + 4))
        px2 = int(round(pb.get("x", 0) + pb.get("w", 0) - bx + 4))
        py2 = int(round(pb.get("y", 0) + pb.get("h", 0) - by + 4))
        printed_rel.append((px1, py1, px2, py2))

    crop_bgr = pcu.warp_polygon_crop(img_bgr, pts, pad_px=4)
    res = sig_svc.segment_signature_opencv(crop_bgr, auto_clean=payload.auto_clean, printed_boxes_rel=printed_rel)
    res.pop("mask_array", None)
    return {"status": "ok", **res}


@annotations_router.post("/signature/auto-segment")
def api_signature_auto_segment(payload: SegmentSignaturePayload):
    """POST /api/v1/annotations/signature/auto-segment — Local signature & printed-text separation."""
    return v3_segment_signature(payload)


@annotations_router.post("/signature/auto-clean")
def api_signature_auto_clean(payload: SegmentSignaturePayload):
    """POST /api/v1/annotations/signature/auto-clean — Remove confident printed-text contamination."""
    payload.auto_clean = True
    return v3_segment_signature(payload)


class ElementSegmentPayload(SegmentSignaturePayload):
    element_type: str = "signature"  # signature | stamp | seal


class ElementSaveMaskPayload(SaveSignatureMaskPayload):
    element_type: str = "signature"


@annotations_router.post("/element/auto-segment")
def api_element_auto_segment(payload: ElementSegmentPayload):
    """POST /api/v1/annotations/element/auto-segment — Unified signature, stamp, and seal segmentation."""
    from app.services import element_segmentation_service as elem_svc
    from app.services import polygon_crop_utils as pcu
    from app.services import signature_segmentation_service as sig_svc

    img_path = svc.safe_resolve_under(svc.DOC_DIR, payload.relative_path)
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    img_bgr = sig_svc.load_image_cached(img_path)
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Unable to read image.")

    if payload.polygon_points and len(payload.polygon_points) == 4:
        pts = payload.polygon_points
        bx, by, _, _ = pcu.polygon_to_bbox(pts)
    elif None not in (payload.x, payload.y, payload.w, payload.h):
        pts = pcu.rect_to_polygon(payload.x, payload.y, payload.w, payload.h, payload.rotation_angle)
        bx, by = payload.x, payload.y
    else:
        raise HTTPException(status_code=400, detail="Provide either 4 polygon_points or x,y,w,h.")

    printed_rel = [
        (
            int(round(pb.get("x", 0) - bx + 4)),
            int(round(pb.get("y", 0) - by + 4)),
            int(round(pb.get("x", 0) + pb.get("w", 0) - bx + 4)),
            int(round(pb.get("y", 0) + pb.get("h", 0) - by + 4)),
        )
        for pb in (payload.printed_boxes or [])
    ]
    crop_bgr = pcu.warp_polygon_crop(img_bgr, pts, pad_px=4)
    res = elem_svc.segment_element(payload.element_type, crop_bgr, auto_clean=payload.auto_clean, printed_boxes_rel=printed_rel)
    return {"status": "ok", **res}


@annotations_router.post("/element/save-mask")
def api_element_save_mask(payload: ElementSaveMaskPayload):
    """POST /api/v1/annotations/element/save-mask — Save verified signature, stamp, or seal mask."""
    from app.services import element_segmentation_service as elem_svc
    from app.services import polygon_crop_utils as pcu
    from app.services import signature_segmentation_service as sig_svc

    img_path = svc.safe_resolve_under(svc.DOC_DIR, payload.relative_path)
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    img_bgr = sig_svc.load_image_cached(img_path)
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Unable to read image.")

    pts = (
        payload.polygon_points
        if payload.polygon_points and len(payload.polygon_points) == 4
        else pcu.rect_to_polygon(payload.x, payload.y, payload.w, payload.h, payload.rotation_angle)
    )
    crop_bgr = pcu.warp_polygon_crop(img_bgr, pts, pad_px=4)
    rec = elem_svc.save_element_mask(
        element_type=payload.element_type,
        file_name=payload.file_name,
        box_index=payload.box_index,
        mask_png_b64=payload.mask_png_b64,
        crop_bgr=crop_bgr,
        verification_status=payload.verification_status,
    )
    return {"status": "ok", "record": rec}


@annotations_router.get("/element/saved-mask")
def api_element_get_saved_mask(
    element_type: str = Query(default="signature"),
    file_name: str = Query(...),
    box_index: int = Query(default=0),
):
    """Return previously saved mask PNG + CSV/JSON record if this element was already saved."""
    import json
    import cv2
    from app.services import element_segmentation_service as elem_svc
    from app.services import signature_segmentation_service as sig_svc

    et = element_type.lower().strip()
    out_dir = elem_svc.ELEMENT_DIRS.get(et)
    if out_dir is None:
        return {"exists": False}
    stem = Path(file_name).stem
    mask_path = out_dir / (f"{stem}_sig{box_index:02d}_mask.png" if et == "signature" else f"{stem}_{et}{box_index:02d}_mask.png")
    csv_path = sig_svc.FEATURES_CSV if et == "signature" else (out_dir / f"{et}_features.csv")
    json_path = sig_svc.FEATURES_JSON if et == "signature" else (out_dir / f"{et}_features.json")

    saved_record: Optional[Dict[str, Any]] = None
    if json_path.exists():
        try:
            records = json.loads(json_path.read_text(encoding="utf-8"))
            for r in records:
                if (
                    str(r.get("source_document", "")).lower() == file_name.lower()
                    and int(r.get("box_index", -1)) == int(box_index)
                ):
                    saved_record = r
                    break
        except Exception:
            saved_record = None

    # Fallback: check recorded mask_path if file was saved under a legacy folder
    resolved_mask = mask_path if mask_path.exists() else None
    if resolved_mask is None and saved_record and saved_record.get("mask_path"):
        cand = sig_svc.ROOT / str(saved_record["mask_path"])
        if cand.exists():
            resolved_mask = cand

    if resolved_mask is None and saved_record is None:
        return {"exists": False, "csv_path": str(csv_path.relative_to(sig_svc.ROOT))}

    mask_u8 = cv2.imread(str(resolved_mask), cv2.IMREAD_GRAYSCALE) if resolved_mask else None
    return {
        "exists": True,
        "mask_path": str(resolved_mask.relative_to(sig_svc.ROOT)) if resolved_mask else str((saved_record or {}).get("mask_path", "")),
        "csv_path": str(csv_path.relative_to(sig_svc.ROOT)),
        "mask_b64": sig_svc._encode_png_b64(mask_u8) if mask_u8 is not None else "",
        "record": saved_record,
    }


@annotations_router.post("/signature/recompute-from-mask")
def api_signature_recompute_from_mask(payload: RecomputeMaskPayload):
    """Recompute all previews (mask, overlay, isolated, skeleton), features, and quality from edited mask."""
    from app.services import polygon_crop_utils as pcu
    from app.services import signature_segmentation_service as sig_svc

    img_path = svc.safe_resolve_under(svc.DOC_DIR, payload.relative_path)
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    img_bgr = sig_svc.load_image_cached(img_path)
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Unable to read image.")

    if payload.polygon_points and len(payload.polygon_points) == 4:
        pts = payload.polygon_points
        bx, by, _, _ = pcu.polygon_to_bbox(pts)
    elif None not in (payload.x, payload.y, payload.w, payload.h):
        pts = pcu.rect_to_polygon(payload.x, payload.y, payload.w, payload.h, payload.rotation_angle)
        bx, by = payload.x, payload.y
    else:
        raise HTTPException(status_code=400, detail="Provide either 4 polygon_points or x,y,w,h.")

    printed_rel = [
        (
            int(round(pb.get("x", 0) - bx + 4)),
            int(round(pb.get("y", 0) - by + 4)),
            int(round(pb.get("x", 0) + pb.get("w", 0) - bx + 4)),
            int(round(pb.get("y", 0) + pb.get("h", 0) - by + 4)),
        )
        for pb in (payload.printed_boxes or [])
    ]
    crop_bgr = pcu.warp_polygon_crop(img_bgr, pts, pad_px=4)
    res = sig_svc.recompute_from_edited_mask(crop_bgr, payload.mask_png_b64, printed_boxes_rel=printed_rel)
    res.pop("mask_array", None)
    return {"status": "ok", **res}


@router.post("/v3/save_signature_mask")
def v3_save_signature_mask(payload: SaveSignatureMaskPayload):
    """Save a verified/edited signature mask PNG and export stroke features to CSV & JSON."""
    import cv2
    from app.services import polygon_crop_utils as pcu
    from app.services import signature_segmentation_service as sig_svc

    img_path = svc.safe_resolve_under(svc.DOC_DIR, payload.relative_path)
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    img_bgr = cv2.imread(str(img_path))
    if img_bgr is None:
        raise HTTPException(status_code=400, detail="Unable to read image.")

    pts = (
        payload.polygon_points
        if payload.polygon_points and len(payload.polygon_points) == 4
        else pcu.rect_to_polygon(payload.x, payload.y, payload.w, payload.h, payload.rotation_angle)
    )
    crop_bgr = pcu.warp_polygon_crop(img_bgr, pts, pad_px=4)
    rec = sig_svc.save_verified_signature_mask(
        file_name=payload.file_name,
        box_index=payload.box_index,
        mask_png_b64=payload.mask_png_b64,
        crop_bgr=crop_bgr,
        verification_status=payload.verification_status,
        capture_metadata=payload.capture_metadata,
    )
    return {"status": "ok", "record": rec}


@router.get("/v3/export_features")
def v3_export_signature_features():
    """Download extracted signature stroke features CSV."""
    from app.services import signature_segmentation_service as sig_svc

    if not sig_svc.FEATURES_CSV.exists():
        raise HTTPException(status_code=404, detail="No signature stroke features exported yet.")
    return FileResponse(str(sig_svc.FEATURES_CSV), media_type="text/csv", filename="signature_stroke_features.csv")



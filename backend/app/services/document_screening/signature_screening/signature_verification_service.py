"""
Signature Screening Module for OFPHIL Pipeline 1 — Stage 4.
Implements:
1. Signature Region Localization (Morphological Stroke Clustering + Aspect Ratio + IoU NMS)
2. Signature Cropping & Annotated Document Generation
3. Stroke Continuity, Curvature & Stroke-Width Analysis
4. Skeletonization / Thinning Analysis
5. ORB Reference Signature Matching (returns NOT_EVALUATED when no reference specimen exists)

Statuses:
- SIGNATURE_DETECTED
- SIGNATURE_NOT_DETECTED
- REFERENCE_MATCHED
- REFERENCE_MISMATCH
- NOT_EVALUATED
"""
from pathlib import Path
from typing import Any, Dict, List, Optional
import cv2
import numpy as np

from app.shared.logging.logger import get_logger

logger = get_logger("SignatureScreeningModule")


def _bbox_iou(a: List[int], b: List[int]) -> float:
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    if inter <= 0:
        return 0.0
    area_a = max(1, (a[2] - a[0]) * (a[3] - a[1]))
    area_b = max(1, (b[2] - b[0]) * (b[3] - b[1]))
    return inter / float(area_a + area_b - inter)


class SignatureScreeningService:
    """Dedicated Signature Screening Module with NMS filtering and visual crop generation."""

    def __init__(
        self,
        min_signature_width: int = 60,
        min_signature_height: int = 20,
        min_density: float = 0.02,
        max_density: float = 0.55,
        max_candidates: int = 5,
    ):
        self.min_width = min_signature_width
        self.min_height = min_signature_height
        self.min_density = min_density
        self.max_density = max_density
        self.max_candidates = max_candidates

    def localize_signature_regions(
        self, image_np: np.ndarray, search_lower_band_only: bool = True
    ) -> List[Dict[str, Any]]:
        h, w = image_np.shape[:2]
        if h < 40 or w < 40:
            return []

        gray = cv2.cvtColor(image_np, cv2.COLOR_BGR2GRAY) if len(image_np.shape) == 3 else image_np
        roi_y_start = int(h * 0.45) if search_lower_band_only else 0
        roi = gray[roi_y_start:, :]

        _, thresh = cv2.threshold(roi, 180, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (19, 5))
        dilated = cv2.dilate(thresh, kernel, iterations=1)
        contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        min_w = max(self.min_width, int(w * 0.08))
        raw_candidates: List[Dict[str, Any]] = []
        for cnt in contours:
            x, y, cw, ch = cv2.boundingRect(cnt)
            area = cw * ch
            aspect = float(cw) / float(max(1, ch))
            if (
                min_w <= cw <= w * 0.65
                and self.min_height <= ch <= h * 0.25
                and area >= 1200
                and 1.5 <= aspect <= 12.0
            ):
                roi_crop = thresh[y : y + ch, x : x + cw]
                ink_ratio = float(np.count_nonzero(roi_crop)) / float(max(1, area))
                if self.min_density <= ink_ratio <= self.max_density:
                    num_labels, _, _, _ = cv2.connectedComponentsWithStats(roi_crop)
                    # Prefer connected cursive strokes over fragmented printed text lines
                    if num_labels <= 45:
                        score = float(area) * (1.0 / max(1.0, num_labels * 0.5))
                        raw_candidates.append({
                            "bounding_box": [int(x), int(roi_y_start + y), int(x + cw), int(roi_y_start + y + ch)],
                            "width": int(cw),
                            "height": int(ch),
                            "aspect_ratio": round(aspect, 2),
                            "ink_density": round(ink_ratio, 4),
                            "connected_components": int(num_labels),
                            "_rank_score": score,
                        })

        # Non-Maximum Suppression (IoU >= 0.25) to eliminate overlapping/duplicate boxes
        raw_candidates.sort(key=lambda c: c["_rank_score"], reverse=True)
        filtered: List[Dict[str, Any]] = []
        for cand in raw_candidates:
            if any(_bbox_iou(cand["bounding_box"], kept["bounding_box"]) >= 0.25 for kept in filtered):
                continue
            cand.pop("_rank_score", None)
            filtered.append(cand)
            if len(filtered) >= self.max_candidates:
                break

        filtered.sort(key=lambda c: c["bounding_box"][1], reverse=True)
        return filtered

    def analyze_stroke_structure(self, signature_crop: np.ndarray) -> Dict[str, Any]:
        if signature_crop is None or signature_crop.size == 0:
            return {"status": "INSUFFICIENT_EVIDENCE", "details": "Empty signature crop."}

        gray = cv2.cvtColor(signature_crop, cv2.COLOR_BGR2GRAY) if len(signature_crop.shape) == 3 else signature_crop
        _, thresh = cv2.threshold(gray, 180, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)

        skeleton = cv2.ximgproc.thinning(thresh) if hasattr(cv2, "ximgproc") else thresh
        stroke_pixels = int(np.count_nonzero(skeleton))
        total_pixels = max(1, gray.shape[0] * gray.shape[1])

        dist_transform = cv2.distanceTransform(thresh, cv2.DIST_L2, 3)
        nonzero_dist = dist_transform[dist_transform > 0]
        mean_stroke_width_px = round(float(np.mean(nonzero_dist) * 2.0), 2) if nonzero_dist.size > 0 else 0.0

        laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        continuity_score = round(min(1.0, stroke_pixels / (total_pixels * 0.08)), 3)

        return {
            "status": "PASSED" if continuity_score >= 0.20 else "SUSPICIOUS",
            "stroke_continuity_score": continuity_score,
            "mean_stroke_width_px": mean_stroke_width_px,
            "stroke_laplacian_sharpness": round(laplacian_var, 2),
            "is_blurred_or_pixelated": laplacian_var < 35.0,
            "structural_density": round(float(stroke_pixels) / float(total_pixels), 4),
        }

    def match_reference_signature(
        self,
        candidate_crop: np.ndarray,
        reference_specimen: Optional[np.ndarray] = None,
        reference_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        if reference_specimen is None or reference_specimen.size == 0:
            return {
                "status": "NOT_EVALUATED",
                "similarity_score": None,
                "reference_id": None,
                "reason": "No verified reference signature specimen supplied for ORB comparison.",
            }

        try:
            orb = cv2.ORB_create(nfeatures=200)
            kp1, des1 = orb.detectAndCompute(candidate_crop, None)
            kp2, des2 = orb.detectAndCompute(reference_specimen, None)
            if des1 is None or des2 is None or len(kp1) < 5 or len(kp2) < 5:
                return {
                    "status": "NOT_EVALUATED",
                    "similarity_score": None,
                    "reference_id": reference_id,
                    "reason": "Insufficient distinctive keypoints in candidate or reference signature.",
                }
            bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
            matches = sorted(bf.match(des1, des2), key=lambda x: x.distance)
            good_matches = [m for m in matches if m.distance < 50]
            similarity = round(float(len(good_matches)) / float(max(len(kp1), len(kp2))), 4)
            return {
                "status": "REFERENCE_MATCHED" if similarity >= 0.35 else "REFERENCE_MISMATCH",
                "similarity_score": similarity,
                "reference_id": reference_id,
                "good_matches_count": len(good_matches),
                "reason": f"ORB comparison against reference specimen {reference_id} yielded similarity {similarity:.2f}.",
            }
        except Exception as e:
            return {
                "status": "NOT_EVALUATED",
                "similarity_score": None,
                "reference_id": reference_id,
                "reason": f"Reference comparison error: {e}",
            }

    def screen(
        self,
        image_np: np.ndarray,
        reference_specimen: Optional[np.ndarray] = None,
        reference_id: Optional[str] = None,
        output_dir: Optional[Any] = None,
    ) -> Dict[str, Any]:
        regions = self.localize_signature_regions(image_np)
        signatures_detected_count = len(regions)
        presence = signatures_detected_count > 0

        if not presence:
            return {
                "status": "NOT_EVALUATED",
                "presence": False,
                "signature_status": "SIGNATURE_NOT_DETECTED",
                "signatures_detected_count": 0,
                "regions": [],
                "crop_artifacts": [],
                "annotated_artifact": None,
                "stroke_analysis": {"status": "NOT_EVALUATED"},
                "reference_matching": {"status": "NOT_EVALUATED", "reason": "No candidate signature detected."},
                "engine_version": "OFPHIL-Signature-Screening-v2.1",
                "details": "No candidate handwritten signature regions detected.",
                "disclaimer": "Signature detection only; does not establish signer identity or legal authenticity.",
            }

        # Save real cropped signature PNGs and annotated document PNG if output_dir provided
        crop_artifacts: List[str] = []
        annotated_artifact: Optional[str] = None
        if output_dir is not None:
            out_path = Path(output_dir)
            out_path.mkdir(parents=True, exist_ok=True)
            annotated = image_np.copy()
            for idx, reg in enumerate(regions, start=1):
                x1, y1, x2, y2 = reg["bounding_box"]
                crop_img = image_np[y1:y2, x1:x2]
                if crop_img.size > 0:
                    key = f"signature_crop_{idx}"
                    cv2.imwrite(str(out_path / f"{key}.png"), crop_img)
                    reg["crop_artifact"] = key
                    crop_artifacts.append(key)
                cv2.rectangle(annotated, (x1, y1), (x2, y2), (11, 107, 58), 3)
                cv2.putText(annotated, f"Signature #{idx}", (x1, max(18, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (11, 107, 58), 2)
            cv2.imwrite(str(out_path / "signature_annotated.png"), annotated)
            annotated_artifact = "signature_annotated"

        best_region = regions[0]
        bx1, by1, bx2, by2 = best_region["bounding_box"]
        crop = image_np[by1:by2, bx1:bx2]

        stroke_res = self.analyze_stroke_structure(crop)
        ref_res = self.match_reference_signature(crop, reference_specimen, reference_id)

        if ref_res.get("status") == "REFERENCE_MISMATCH":
            status = "SUSPICIOUS"
            sig_status = "REFERENCE_MISMATCH"
            details = f"Detected signature deviates from reference specimen {reference_id}."
        elif ref_res.get("status") == "REFERENCE_MATCHED":
            status = "PASSED"
            sig_status = "REFERENCE_MATCHED"
            details = f"Detected {signatures_detected_count} signature region(s); primary region matched reference {reference_id}."
        elif stroke_res.get("is_blurred_or_pixelated"):
            status = "SUSPICIOUS"
            sig_status = "SIGNATURE_DETECTED"
            details = f"Detected {signatures_detected_count} signature region(s), but primary stroke region exhibits low sharpness."
        else:
            status = "PASSED"
            sig_status = "SIGNATURE_DETECTED"
            details = f"Detected {signatures_detected_count} candidate signature region(s) with normal stroke continuity."

        return {
            "status": status,
            "presence": True,
            "signature_status": sig_status,
            "signatures_detected_count": signatures_detected_count,
            "regions": regions,
            "primary_bounding_box": [bx1, by1, bx2, by2],
            "crop_artifacts": crop_artifacts,
            "annotated_artifact": annotated_artifact,
            "stroke_analysis": stroke_res,
            "reference_matching": ref_res,
            "engine_version": "OFPHIL-Signature-Screening-v2.1",
            "details": details,
            "disclaimer": "Signature detection and stroke screening only; does not prove signer identity or legal authenticity.",
        }


signature_screening_service = SignatureScreeningService()

"""
Stamp and Seal Screening Module for OFPHIL Pipeline 1 — Stage 4.
Implements:
1. Stamp / Seal Localization (Tightened Circular Hough Transform + Color Ink Contours + IoU NMS)
2. Geometric Structure & Circularity Analysis (4 * pi * Area / Perimeter^2)
3. Stamp Cropping & Annotated Document Generation
4. Reference Stamp Template Matching (returns NOT_EVALUATED when no reference specimen exists)

Statuses:
- STAMP_DETECTED
- STAMP_NOT_DETECTED
- REFERENCE_MATCHED
- REFERENCE_MISMATCH
- NOT_EVALUATED
"""
from pathlib import Path
from typing import Any, Dict, List, Optional
import cv2
import numpy as np

from app.shared.logging.logger import get_logger

logger = get_logger("StampSealScreeningModule")


def _bbox_iou(a: List[int], b: List[int]) -> float:
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    if inter <= 0:
        return 0.0
    area_a = max(1, (a[2] - a[0]) * (a[3] - a[1]))
    area_b = max(1, (b[2] - b[0]) * (b[3] - b[1]))
    return inter / float(area_a + area_b - inter)


class StampSealScreeningService:
    """Dedicated Stamp and Seal Screening Module with NMS suppression and visual crop generation."""

    def __init__(
        self,
        min_stamp_radius: int = 32,
        max_stamp_radius: int = 160,
        circularity_threshold: float = 0.55,
        max_candidates: int = 5,
    ):
        self.min_radius = min_stamp_radius
        self.max_radius = max_stamp_radius
        self.circularity_threshold = circularity_threshold
        self.max_candidates = max_candidates

    def localize_stamps_and_seals(self, image_np: np.ndarray) -> List[Dict[str, Any]]:
        h, w = image_np.shape[:2]
        if h < 50 or w < 50:
            return []

        gray = cv2.cvtColor(image_np, cv2.COLOR_BGR2GRAY) if len(image_np.shape) == 3 else image_np
        raw_candidates: List[Dict[str, Any]] = []

        # 1. Ink color & morphological contour analysis (blue/red/purple official ink, tightened saturation)
        if len(image_np.shape) == 3:
            hsv = cv2.cvtColor(image_np, cv2.COLOR_BGR2HSV)
            ycrcb = cv2.cvtColor(image_np, cv2.COLOR_BGR2YCrCb)
            skin_mask_full = cv2.inRange(ycrcb, np.array([0, 133, 77]), np.array([255, 175, 130]))
            blue_mask = cv2.inRange(hsv, np.array([95, 75, 45]), np.array([135, 255, 255]))
            red_mask1 = cv2.inRange(hsv, np.array([0, 75, 45]), np.array([10, 255, 255]))
            red_mask2 = cv2.inRange(hsv, np.array([170, 75, 45]), np.array([180, 255, 255]))
            color_mask = cv2.bitwise_or(blue_mask, cv2.bitwise_or(red_mask1, red_mask2))

            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7))
            dilated = cv2.dilate(color_mask, kernel, iterations=2)
            contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            edges_gray = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 1), 50, 150)

            for cnt in contours:
                x, y, cw, ch = cv2.boundingRect(cnt)
                box_area = max(1, cw * ch)
                aspect = float(cw) / float(max(1, ch))
                area = cv2.contourArea(cnt)
                perimeter = cv2.arcLength(cnt, True)
                if not (area >= 1600 and 45 <= cw <= w * 0.42 and 45 <= ch <= h * 0.38 and 0.38 <= aspect <= 2.6):
                    continue
                skin_ratio = float(np.count_nonzero(skin_mask_full[y : y + ch, x : x + cw])) / float(box_area)
                if skin_ratio > 0.18:
                    continue
                raw_ink_ratio = float(np.count_nonzero(color_mask[y : y + ch, x : x + cw])) / float(box_area)
                edge_density = float(np.count_nonzero(edges_gray[y : y + ch, x : x + cw])) / float(box_area)
                if not (0.025 <= raw_ink_ratio <= 0.58 and edge_density >= 0.03):
                    continue
                circularity = (4 * np.pi * area) / (perimeter ** 2) if perimeter > 0 else 0.0
                geom = "CIRCULAR_SEAL" if circularity >= self.circularity_threshold else "RECTANGULAR_STAMP"
                raw_candidates.append({
                    "geometry_type": geom,
                    "bounding_box": [int(x), int(y), int(x + cw), int(y + ch)],
                    "center": [int(x + cw // 2), int(y + ch // 2)],
                    "radius": int(max(cw, ch) // 2),
                    "circularity": round(float(circularity), 3),
                    "source": "color_ink_contour",
                    "_rank_score": float(area) * (1.0 + circularity),
                })

        # 2. Tightened Circular Hough Transform (high accumulator threshold + ink/position guard to avoid decorative logos)
        blurred = cv2.GaussianBlur(gray, (9, 9), 2)
        circles = cv2.HoughCircles(
            blurred,
            cv2.HOUGH_GRADIENT,
            dp=1.2,
            minDist=90,
            param1=130,
            param2=80,
            minRadius=self.min_radius,
            maxRadius=min(self.max_radius, min(h, w) // 3),
        )
        if circles is not None:
            edges = cv2.Canny(blurred, 50, 150)
            hsv_img = cv2.cvtColor(image_np, cv2.COLOR_BGR2HSV) if len(image_np.shape) == 3 else None
            for circle in np.uint16(np.around(circles))[0, :10]:
                cx, cy, r = int(circle[0]), int(circle[1]), int(circle[2])
                x1, y1 = max(0, cx - r), max(0, cy - r)
                x2, y2 = min(w, cx + r), min(h, cy + r)
                if (x2 - x1) < 50 or (y2 - y1) < 50:
                    continue
                patch_edges = edges[y1:y2, x1:x2]
                edge_density = float(np.count_nonzero(patch_edges)) / float(max(1, patch_edges.size))
                if edge_density < 0.05:
                    continue
                # Suppress monochrome decorative circular logos in the top letterhead band (top 25% of page)
                if hsv_img is not None:
                    sat_patch = hsv_img[y1:y2, x1:x2, 1]
                    colored_ratio = float(np.count_nonzero(sat_patch > 55)) / float(max(1, sat_patch.size))
                    if cy < int(h * 0.25) and colored_ratio < 0.04:
                        continue
                raw_candidates.append({
                    "geometry_type": "CIRCULAR_SEAL",
                    "bounding_box": [x1, y1, x2, y2],
                    "center": [cx, cy],
                    "radius": r,
                    "circularity": 0.90,
                    "source": "hough_circle",
                    "_rank_score": float(r * r) * edge_density,
                })

        # IoU Non-Maximum Suppression (>= 0.25) to prevent duplicate/overlapping detections
        raw_candidates.sort(key=lambda c: c["_rank_score"], reverse=True)
        filtered: List[Dict[str, Any]] = []
        for cand in raw_candidates:
            if any(_bbox_iou(cand["bounding_box"], kept["bounding_box"]) >= 0.25 for kept in filtered):
                continue
            cand.pop("_rank_score", None)
            filtered.append(cand)
            if len(filtered) >= self.max_candidates:
                break

        return filtered

    def match_reference_stamp(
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
                "reason": "No verified official issuer stamp specimen supplied for comparison.",
            }
        try:
            orb = cv2.ORB_create(nfeatures=300)
            kp1, des1 = orb.detectAndCompute(candidate_crop, None)
            kp2, des2 = orb.detectAndCompute(reference_specimen, None)
            if des1 is None or des2 is None or len(kp1) < 8 or len(kp2) < 8:
                return {
                    "status": "NOT_EVALUATED",
                    "similarity_score": None,
                    "reference_id": reference_id,
                    "reason": "Insufficient distinctive keypoints in stamp image.",
                }
            bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
            matches = sorted(bf.match(des1, des2), key=lambda x: x.distance)
            good_matches = [m for m in matches if m.distance < 45]
            similarity = round(float(len(good_matches)) / float(max(len(kp1), len(kp2))), 4)
            return {
                "status": "REFERENCE_MATCHED" if similarity >= 0.38 else "REFERENCE_MISMATCH",
                "similarity_score": similarity,
                "reference_id": reference_id,
                "good_matches_count": len(good_matches),
                "reason": f"Matched against issuer reference {reference_id} with similarity {similarity:.2f}.",
            }
        except Exception as e:
            return {
                "status": "NOT_EVALUATED",
                "similarity_score": None,
                "reference_id": reference_id,
                "reason": f"Reference stamp comparison error: {e}",
            }

    def screen(
        self,
        image_np: np.ndarray,
        reference_specimen: Optional[np.ndarray] = None,
        reference_id: Optional[str] = None,
        output_dir: Optional[Any] = None,
        external_regions: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        stamps = (
            list(external_regions)
            if external_regions is not None
            else self.localize_stamps_and_seals(image_np)
        )
        stamps_detected_count = len(stamps)
        presence = stamps_detected_count > 0

        if not presence:
            return {
                "status": "NOT_EVALUATED",
                "presence": False,
                "stamp_status": "STAMP_NOT_DETECTED",
                "stamps_detected_count": 0,
                "regions": [],
                "crop_artifacts": [],
                "annotated_artifact": None,
                "reference_matching": {"status": "NOT_EVALUATED", "reason": "No stamp or seal localized."},
                "engine_version": "OFPHIL-StampSeal-Screening-v2.1",
                "details": "No circular seal or official stamp impression detected on document.",
                "disclaimer": "Stamp presence detection only; does not establish official issuing authority legitimacy.",
            }

        crop_artifacts: List[str] = []
        annotated_artifact: Optional[str] = None
        if output_dir is not None:
            out_path = Path(output_dir)
            out_path.mkdir(parents=True, exist_ok=True)
            annotated = image_np.copy()
            for idx, reg in enumerate(stamps, start=1):
                x1, y1, x2, y2 = reg["bounding_box"]
                crop_img = image_np[y1:y2, x1:x2]
                if crop_img.size > 0:
                    key = f"stamp_crop_{idx}"
                    cv2.imwrite(str(out_path / f"{key}.png"), crop_img)
                    reg["crop_artifact"] = key
                    crop_artifacts.append(key)
                cv2.rectangle(annotated, (x1, y1), (x2, y2), (180, 40, 40), 3)
                cv2.putText(annotated, f"Stamp #{idx}", (x1, max(18, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (180, 40, 40), 2)
            cv2.imwrite(str(out_path / "stamp_annotated.png"), annotated)
            annotated_artifact = "stamp_annotated"

        primary_stamp = stamps[0]
        bx1, by1, bx2, by2 = primary_stamp["bounding_box"]
        crop = image_np[by1:by2, bx1:bx2]
        ref_res = self.match_reference_stamp(crop, reference_specimen, reference_id)

        if ref_res.get("status") == "REFERENCE_MISMATCH":
            status = "SUSPICIOUS"
            stamp_status = "REFERENCE_MISMATCH"
            details = f"Detected stamp deviates from official reference {reference_id}."
        elif ref_res.get("status") == "REFERENCE_MATCHED":
            status = "PASSED"
            stamp_status = "REFERENCE_MATCHED"
            details = f"Detected {stamps_detected_count} stamp/seal region(s); primary region matched reference {reference_id}."
        else:
            status = "PASSED"
            stamp_status = "STAMP_DETECTED"
            details = f"Detected {stamps_detected_count} stamp/seal impression(s) ({primary_stamp['geometry_type']})."

        return {
            "status": status,
            "presence": True,
            "stamp_status": stamp_status,
            "stamps_detected_count": stamps_detected_count,
            "regions": stamps,
            "primary_bounding_box": [bx1, by1, bx2, by2],
            "crop_artifacts": crop_artifacts,
            "annotated_artifact": annotated_artifact,
            "geometry_type": primary_stamp.get("geometry_type"),
            "circularity": primary_stamp.get("circularity"),
            "reference_matching": ref_res,
            "engine_version": "OFPHIL-StampSeal-Screening-v2.2",
            "details": details,
            "disclaimer": "Stamp/seal screening only; does not establish official issuing authority legitimacy.",
        }

    def localize_logos(self, image_np: np.ndarray) -> List[Dict[str, Any]]:
        """Localize institutional emblems / header logos (Stage 3 fallback when YOLO11n is unloaded)."""
        h, w = image_np.shape[:2]
        if h < 80 or w < 80:
            return []

        header_h = int(h * 0.36)
        roi = image_np[:header_h, :]
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY) if len(roi.shape) == 3 else roi
        ycrcb = cv2.cvtColor(roi, cv2.COLOR_BGR2YCrCb) if len(roi.shape) == 3 else None

        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        closed = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel, iterations=2)
        contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        edges = cv2.Canny(cv2.GaussianBlur(gray, (3, 3), 1), 60, 160)

        raw_logos: List[Dict[str, Any]] = []
        for cnt in contours:
            x, y, cw, ch = cv2.boundingRect(cnt)
            aspect = float(cw) / float(max(1, ch))
            area = cw * ch
            if not (38 <= cw <= w * 0.28 and 38 <= ch <= h * 0.24 and area >= 1500 and 0.45 <= aspect <= 2.4):
                continue
            if ycrcb is not None:
                skin_patch = cv2.inRange(ycrcb[y : y + ch, x : x + cw], np.array([0, 133, 77]), np.array([255, 175, 130]))
                if float(np.count_nonzero(skin_patch)) / float(max(1, area)) > 0.20:
                    continue
            edge_density = float(np.count_nonzero(edges[y : y + ch, x : x + cw])) / float(max(1, area))
            fg_ratio = float(np.count_nonzero(binary[y : y + ch, x : x + cw])) / float(max(1, area))
            if edge_density < 0.04 or not (0.04 <= fg_ratio <= 0.65):
                continue
            raw_logos.append({
                "bounding_box": [int(x), int(y), int(x + cw), int(y + ch)],
                "aspect_ratio": round(aspect, 2),
                "edge_density": round(edge_density, 4),
                "source": "header_emblem_contour",
                "_rank_score": float(area) * edge_density,
            })

        raw_logos.sort(key=lambda c: c["_rank_score"], reverse=True)
        filtered: List[Dict[str, Any]] = []
        for cand in raw_logos:
            if any(_bbox_iou(cand["bounding_box"], kept["bounding_box"]) >= 0.25 for kept in filtered):
                continue
            cand.pop("_rank_score", None)
            filtered.append(cand)
            if len(filtered) >= self.max_candidates:
                break
        return filtered

    def screen_logos(
        self,
        image_np: np.ndarray,
        output_dir: Optional[Any] = None,
        external_regions: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Screen institutional logo presence and save crops/annotated PNG artifacts."""
        logos = list(external_regions) if external_regions is not None else self.localize_logos(image_np)
        count = len(logos)
        if not logos:
            return {
                "status": "NOT_EVALUATED",
                "presence": False,
                "logo_status": "LOGO_NOT_DETECTED",
                "logos_detected_count": 0,
                "regions": [],
                "crop_artifacts": [],
                "annotated_artifact": None,
                "engine_version": "OFPHIL-Element-Localization-v2.2",
                "details": "No institutional emblem or header logo localized.",
            }

        crop_artifacts: List[str] = []
        annotated_artifact: Optional[str] = None
        if output_dir is not None:
            out_path = Path(output_dir)
            out_path.mkdir(parents=True, exist_ok=True)
            annotated = image_np.copy()
            for idx, reg in enumerate(logos, start=1):
                x1, y1, x2, y2 = reg["bounding_box"]
                crop_img = image_np[y1:y2, x1:x2]
                if crop_img.size > 0:
                    key = f"logo_crop_{idx}"
                    cv2.imwrite(str(out_path / f"{key}.png"), crop_img)
                    reg["crop_artifact"] = key
                    crop_artifacts.append(key)
                cv2.rectangle(annotated, (x1, y1), (x2, y2), (180, 110, 15), 3)
                cv2.putText(annotated, f"Logo #{idx}", (x1, max(18, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (180, 110, 15), 2)
            cv2.imwrite(str(out_path / "logo_annotated.png"), annotated)
            annotated_artifact = "logo_annotated"

        return {
            "status": "PASSED",
            "presence": True,
            "logo_status": "LOGO_DETECTED",
            "logos_detected_count": count,
            "regions": logos,
            "crop_artifacts": crop_artifacts,
            "annotated_artifact": annotated_artifact,
            "engine_version": "OFPHIL-Element-Localization-v2.2",
            "details": f"Localized {count} institutional logo/emblem region(s).",
        }


stamp_seal_screening_service = StampSealScreeningService()

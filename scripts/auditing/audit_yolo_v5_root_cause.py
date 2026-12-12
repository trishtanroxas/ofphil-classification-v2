"""Comprehensive CPU-only, read-only root cause audit of YOLO11s-Seg V5 Combined dataset."""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DS = ROOT / "data/processed/yolo11s_seg_stage3_v5_combined"
OUT = ROOT / "reports/pipeline_1/stage_03_element_localization"
OVERLAY_DIR = OUT / "v5_audit_overlays"
OVERLAY_DIR.mkdir(parents=True, exist_ok=True)

CLASS_NAMES = {0: "SIGNATURE", 1: "SEAL_OR_STAMP", 2: "LOGO"}
COLORS = {0: (0, 200, 0), 1: (0, 140, 255), 2: (255, 80, 80)}
EXCLUDED_3 = {"ind_a_041.jpg", "med_a_059.jpg", "med_a_092.jpg"}


def dhash64(img_bgr: np.ndarray) -> str:
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    r = cv2.resize(gray, (9, 8), interpolation=cv2.INTER_AREA)
    return "".join("1" if b else "0" for b in (r[:, 1:] > r[:, :-1]).flatten())


def poly_area_norm(xs: list[float], ys: list[float]) -> float:
    x = np.array(xs, dtype=np.float64)
    y = np.array(ys, dtype=np.float64)
    return float(0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


def source_bucket(fname: str) -> str:
    if fname.startswith("pub_v5_staver"):
        return "staver_public_stamp"
    if fname.startswith("pub_v5_"):
        return "public_signature_supp"
    if "_a_" in fname.lower():
        return "ofphil_authentic"
    return "ofphil_synthetic"


def main() -> None:
    issues: list[dict] = []
    class_rows: list[dict] = []
    size_rows: list[dict] = []
    source_stats: dict[str, dict] = defaultdict(lambda: {"images": 0, "SIGNATURE": 0, "SEAL_OR_STAMP": 0, "LOGO": 0, "blur_vals": [], "mean_luma": []})

    sha_by_split: dict[str, dict[str, str]] = {"train": {}, "val": {}, "test": {}}
    dhash_by_split: dict[str, dict[str, str]] = {"train": {}, "val": {}, "test": {}}
    excluded_diag: dict[str, dict] = {}
    overlays_saved: list[str] = []
    overlay_quota = {"ofphil_authentic": 4, "public_signature_supp": 3, "staver_public_stamp": 3, "excluded": 3}
    overlay_done = Counter()

    for split in ["train", "val", "test"]:
        img_dir = DS / "images" / split
        lbl_dir = DS / "labels" / split
        imgs = sorted(img_dir.glob("*"))
        cls_counts = Counter()
        size_buckets = defaultdict(list)

        for img_p in imgs:
            src = source_bucket(img_p.name)
            lbl_p = lbl_dir / f"{img_p.stem}.txt"
            raw = img_p.read_bytes()
            sha = hashlib.sha256(raw).hexdigest()[:16]
            if sha in sha_by_split[split]:
                issues.append({"split": split, "file": img_p.name, "source": src, "severity": "MEDIUM", "issue_type": "within_split_exact_dup", "detail": f"dup of {sha_by_split[split][sha]}"})
            sha_by_split[split][sha] = img_p.name

            im = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
            if im is None:
                issues.append({"split": split, "file": img_p.name, "source": src, "severity": "HIGH", "issue_type": "corrupt_image", "detail": "cv2.imdecode failed"})
                continue
            h, w = im.shape[:2]
            dh = dhash64(im)
            dhash_by_split[split][dh] = img_p.name

            gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
            blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
            luma = float(gray.mean())
            if split == "train":
                source_stats[src]["images"] += 1
                source_stats[src]["blur_vals"].append(blur_var)
                source_stats[src]["mean_luma"].append(luma)

            if not lbl_p.exists():
                issues.append({"split": split, "file": img_p.name, "source": src, "severity": "HIGH", "issue_type": "missing_label", "detail": "no .txt file"})
                continue

            lines = [l.strip() for l in lbl_p.read_text(encoding="utf-8").splitlines() if l.strip()]
            if not lines:
                issues.append({"split": split, "file": img_p.name, "source": src, "severity": "HIGH", "issue_type": "empty_label", "detail": "0 annotations"})
                continue

            img_polys = []
            oob_vals = []
            bad_lines = 0
            for idx, line in enumerate(lines):
                parts = line.split()
                if len(parts) < 7 or len(parts) % 2 == 0:
                    bad_lines += 1
                    issues.append({"split": split, "file": img_p.name, "source": src, "severity": "HIGH", "issue_type": "malformed_polygon", "detail": f"line {idx}: {len(parts)} tokens"})
                    continue
                cls_id = int(float(parts[0]))
                if cls_id not in CLASS_NAMES:
                    issues.append({"split": split, "file": img_p.name, "source": src, "severity": "HIGH", "issue_type": "invalid_class_id", "detail": f"class={cls_id}"})
                    continue
                coords = [float(v) for v in parts[1:]]
                xs, ys = coords[0::2], coords[1::2]
                oob = [v for v in coords if v < 0.0 or v > 1.0]
                if oob:
                    oob_vals.extend(oob)
                    issues.append({"split": split, "file": img_p.name, "source": src, "severity": "CRITICAL", "issue_type": "out_of_bounds_coord", "detail": f"line {idx}: min={min(oob):.4f}, max={max(oob):.4f}"})
                bw = max(xs) - min(xs)
                bh = max(ys) - min(ys)
                area = poly_area_norm(xs, ys)
                bbox_area = max(1e-9, bw * bh)
                fill_ratio = area / bbox_area
                if area < 1e-5 or bw < 0.005 or bh < 0.005:
                    issues.append({"split": split, "file": img_p.name, "source": src, "severity": "MEDIUM", "issue_type": "degenerate_tiny_poly", "detail": f"cls={CLASS_NAMES[cls_id]} area={area:.6f}"})
                if fill_ratio > 0.96 and cls_id == 0:
                    issues.append({"split": split, "file": img_p.name, "source": src, "severity": "LOW", "issue_type": "suspected_boxy_signature_mask", "detail": f"fill_ratio={fill_ratio:.3f}"})

                cls_counts[cls_id] += 1
                if split == "train":
                    source_stats[src][CLASS_NAMES[cls_id]] += 1
                size_buckets[cls_id].append((bw, bh, area, bw / max(1e-6, bh)))
                img_polys.append((cls_id, np.array(list(zip([x * w for x in xs], [y * h for y in ys])), dtype=np.int32)))

            if img_p.name in EXCLUDED_3:
                excluded_diag[img_p.name] = {
                    "split": split,
                    "shape": [h, w],
                    "num_lines": len(lines),
                    "bad_lines": bad_lines,
                    "oob_count": len(oob_vals),
                    "oob_min": min(oob_vals) if oob_vals else None,
                    "oob_max": max(oob_vals) if oob_vals else None,
                }

            # Save representative overlays
            want_key = "excluded" if img_p.name in EXCLUDED_3 else (src if split == "train" else None)
            if want_key and overlay_done[want_key] < overlay_quota.get(want_key, 0):
                vis = im.copy()
                for cid, pts in img_polys:
                    cv2.polylines(vis, [pts], True, COLORS[cid], 3)
                    x0, y0 = int(pts[:, 0].min()), max(18, int(pts[:, 1].min()) - 6)
                    cv2.putText(vis, CLASS_NAMES[cid], (x0, y0), cv2.FONT_HERSHEY_SIMPLEX, 0.7, COLORS[cid], 2)
                # Resize for lightweight inspection preview
                scale = min(1.0, 1000.0 / max(h, w))
                if scale < 1.0:
                    vis = cv2.resize(vis, (int(w * scale), int(h * scale)))
                out_ov = OVERLAY_DIR / f"{want_key}_{img_p.stem}.jpg"
                cv2.imwrite(str(out_ov), vis, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
                overlays_saved.append(out_ov.name)
                overlay_done[want_key] += 1

        total_inst = sum(cls_counts.values())
        for cid in [0, 1, 2]:
            cnt = cls_counts[cid]
            class_rows.append({
                "split": split,
                "images": len(imgs),
                "class_id": cid,
                "class_name": CLASS_NAMES[cid],
                "instances": cnt,
                "pct_of_split": round(100.0 * cnt / max(1, total_inst), 2),
            })
            arr = np.array(size_buckets[cid]) if size_buckets[cid] else np.zeros((1, 4))
            small_lt1pct = int(np.sum(arr[:, 2] < 0.01)) if size_buckets[cid] else 0
            size_rows.append({
                "split": split,
                "class_name": CLASS_NAMES[cid],
                "count": cnt,
                "median_w_norm": round(float(np.median(arr[:, 0])), 4),
                "median_h_norm": round(float(np.median(arr[:, 1])), 4),
                "median_area_norm": round(float(np.median(arr[:, 2])), 5),
                "p10_area_norm": round(float(np.percentile(arr[:, 2], 10)), 5),
                "median_aspect_ratio": round(float(np.median(arr[:, 3])), 2),
                "small_objects_lt1pct_area": small_lt1pct,
                "small_objects_pct": round(100.0 * small_lt1pct / max(1, cnt), 2),
            })

    # Cross-split leakage check
    leakage = {
        "exact_sha256_overlap": {
            "train_val": len(set(sha_by_split["train"]) & set(sha_by_split["val"])),
            "train_test": len(set(sha_by_split["train"]) & set(sha_by_split["test"])),
            "val_test": len(set(sha_by_split["val"]) & set(sha_by_split["test"])),
        },
        "dhash64_overlap": {
            "train_val": len(set(dhash_by_split["train"]) & set(dhash_by_split["val"])),
            "train_test": len(set(dhash_by_split["train"]) & set(dhash_by_split["test"])),
            "val_test": len(set(dhash_by_split["val"]) & set(dhash_by_split["test"])),
        },
        "excluded_3_training_images_diag": excluded_diag,
        "overlays_saved": overlays_saved,
    }

    # Write CSVs & JSON
    with (OUT / "YOLO_V5_ANNOTATION_ISSUES.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["split", "file", "source", "severity", "issue_type", "detail"])
        w.writeheader()
        w.writerows(issues)

    with (OUT / "YOLO_V5_CLASS_DISTRIBUTION.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["split", "images", "class_id", "class_name", "instances", "pct_of_split"])
        w.writeheader()
        w.writerows(class_rows)

    with (OUT / "YOLO_V5_OBJECT_SIZE_ANALYSIS.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["split", "class_name", "count", "median_w_norm", "median_h_norm", "median_area_norm", "p10_area_norm", "median_aspect_ratio", "small_objects_lt1pct_area", "small_objects_pct"])
        w.writeheader()
        w.writerows(size_rows)

    src_rows = []
    for src, st in sorted(source_stats.items()):
        src_rows.append({
            "source": src,
            "train_images": st["images"],
            "SIGNATURE": st["SIGNATURE"],
            "SEAL_OR_STAMP": st["SEAL_OR_STAMP"],
            "LOGO": st["LOGO"],
            "median_laplacian_blur": round(float(np.median(st["blur_vals"])), 1) if st["blur_vals"] else 0.0,
            "median_brightness_luma": round(float(np.median(st["mean_luma"])), 1) if st["mean_luma"] else 0.0,
        })
    with (OUT / "YOLO_V5_SOURCE_DISTRIBUTION.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["source", "train_images", "SIGNATURE", "SEAL_OR_STAMP", "LOGO", "median_laplacian_blur", "median_brightness_luma"])
        w.writeheader()
        w.writerows(src_rows)

    (OUT / "YOLO_V5_LEAKAGE_AUDIT.json").write_text(json.dumps(leakage, indent=2), encoding="utf-8")

    print("ISSUES_BY_TYPE:", Counter(i["issue_type"] for i in issues))
    print("EXCLUDED_3:", json.dumps(excluded_diag, indent=2))
    print("LEAKAGE:", json.dumps(leakage["exact_sha256_overlap"]), "dHash:", json.dumps(leakage["dhash64_overlap"]))
    print("SOURCE_DIST:", json.dumps(src_rows, indent=2))
    print("SIZE_VAL:", json.dumps([r for r in size_rows if r["split"] == "val"], indent=2))


if __name__ == "__main__":
    main()

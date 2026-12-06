"""Pipeline 1 — Stage 5B: ORB + RANSAC Copy-Move Detection CLI."""
from __future__ import annotations
import argparse, json
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageOps

def analyze_orb_ransac(image_path: str | Path) -> dict:
    with Image.open(image_path) as im:
        gray = np.asarray(ImageOps.exif_transpose(im).convert("L"))
    orb = cv2.ORB_create(nfeatures=1000)
    kps, desc = orb.detectAndCompute(gray, None)
    if desc is None or len(kps) < 10:
        return {"stage": "STAGE_5B_ORB_RANSAC", "status": "NOT_APPLICABLE", "keypoints": len(kps) if kps else 0, "inliers": 0}
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
    matches = bf.knnMatch(desc, desc, k=2)
    good = [m[1] for m in matches if len(m) == 2 and m[1].distance < 40 and np.linalg.norm(np.array(kps[m[1].queryIdx].pt) - np.array(kps[m[1].trainIdx].pt)) > 15.0]
    inliers = 0
    if len(good) >= 4:
        src = np.float32([kps[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
        dst = np.float32([kps[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
        _, mask = cv2.findHomography(src, dst, cv2.RANSAC, 5.0)
        if mask is not None:
            inliers = int(mask.sum())
    return {"stage": "STAGE_5B_ORB_RANSAC", "status": "OK", "keypoints": len(kps), "filtered_matches": len(good), "ransac_inliers": inliers}

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    args = ap.parse_args()
    print(json.dumps(analyze_orb_ransac(args.image), indent=2))

if __name__ == "__main__":
    main()

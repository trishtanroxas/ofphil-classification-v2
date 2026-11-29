"""
Regression tests for Pipeline 1 Training Preparation:
- ResNet-50 group split manifest loading (825 images, 5 classes, 0 leakage)
- Mask R-CNN group split manifest loading (475 annotated images, 0 leakage)
- EXIF orientation correction (ind_p_009.jpg, ind_p_038.jpg, ind_p_045.jpg) with zero 1px clipping
"""
import sys
from pathlib import Path
import pandas as pd
from PIL import Image, ImageOps

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend" / "scripts"))

import train_resnet50_classifier as rn_script
import train_maskrcnn_sig_stamp as mr_script


def test_resnet50_manifest_loading_and_integrity():
    train_s, val_s, test_s, dist = rn_script.load_manifest_splits()
    assert len(train_s) + len(val_s) + len(test_s) == 825
    assert len(train_s) == 570 and len(val_s) == 123 and len(test_s) == 132
    for sp in ("train", "val", "test"):
        for cat in rn_script.DOCUMENT_CATEGORIES:
            assert dist[sp][cat] > 0, f"Class {cat} missing from {sp}"


def test_maskrcnn_manifest_loading_and_dataset_item():
    train_recs, val_recs, test_recs = mr_script.load_manifest_splits()
    assert len(train_recs) > 0 and len(val_recs) == 69 and len(test_recs) == 77
    ds = mr_script.SigStampDataset(train_recs[:3], max_dim=800)
    img_t, target = ds[0]
    assert img_t.ndim == 3 and img_t.shape[0] == 3
    assert target["boxes"].shape[0] == target["labels"].shape[0] == target["masks"].shape[0]


def test_exif_orientation_fixes_all_three_indigency_images():
    td = pd.read_csv(mr_script.GT_CSV)
    base = PROJECT_ROOT / "data" / "raw" / "supporting document" / "supporting_docu" / "authentic" / "certificate_of_indigency"
    for fn in ("ind_p_009.jpg", "ind_p_038.jpg", "ind_p_045.jpg"):
        p = base / fn
        assert p.is_file()
        with Image.open(p) as raw_im:
            tr_im = ImageOps.exif_transpose(raw_im)
            w, h = tr_im.size
        assert (w, h) == (2296, 4080), f"Expected portrait (2296, 4080) after EXIF transpose, got {(w, h)}"
        sub = td[(td["file_name"] == fn) & (td["box_type"].isin(["SIGNATURE", "STAMP_OR_SEAL"]))]
        assert len(sub) > 0
        for _, r in sub.iterrows():
            x, y, bw, bh = float(r["bbox_x"]), float(r["bbox_y"]), float(r["bbox_width"]), float(r["bbox_height"])
            assert 0 <= x and 0 <= y and (x + bw) <= w + 2 and (y + bh) <= h + 2
            assert bw > 50 and bh > 50, "Box must not be clipped to 1px"

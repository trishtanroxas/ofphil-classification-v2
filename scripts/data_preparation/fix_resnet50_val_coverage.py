"""
OFPHIL — CPU-Only ResNet-50 Validation Coverage & Acquisition Bias Correction
- Strictly operates on development data (train + val = 1,049 rows); test rows (205) are copied 100% verbatim untouched.
- Never uses model predictions to select validation samples.
- Groups development images by source_document_id, verified_group_id, sha256_jpeg95,
  Government ID dHash <= 10, and Supporting Doc dHash <= 4.
- Stratifies groups ~80/20 (train/val) across (document_category, authenticity_label, capture_type)
  so ALL 5 categories have representative Authentic, Synthetic, Physical Photo, Scan, and Photocopy coverage in val.
- Replaces placeholder *_N/A template_id values honestly without fabricating provider names.
"""
import csv
import json
import pathlib
from collections import Counter, defaultdict

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[2]
IN_MANIFEST = ROOT / "data/processed/pipeline1_final_v2/stage1_resnet50_jpeg95_v1/manifest_resnet50_jpeg95_v1_locked.csv"
OUT_MANIFEST = ROOT / "data/processed/pipeline1_final_v2/stage1_resnet50_jpeg95_v1/manifest_resnet50_jpeg95_v2_proposed.csv"
OUT_SUMMARY = ROOT / "data/processed/pipeline1_final_v2/stage1_resnet50_jpeg95_v1/resnet50_v2_proposed_summary.json"


def dhash64(p: pathlib.Path) -> int:
    with Image.open(p) as im:
        g = im.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
        px = list(g.getdata())
    bits = 0
    for r in range(8):
        for c in range(8):
            bits = (bits << 1) | (1 if px[r * 9 + c] > px[r * 9 + c + 1] else 0)
    return bits


def main():
    rows = list(csv.DictReader(IN_MANIFEST.open(encoding="utf-8")))
    dev = [dict(r) for r in rows if r["split"] in ("train", "val")]
    test_rows = [dict(r) for r in rows if r["split"] == "test"]  # untouched verbatim!

    # 1. Inspect the 34 excluded val rows
    excl_val = [r for r in dev if r["split"] == "val" and str(r.get("conservative_val_eligible")).lower() != "true"]
    print("EXCLUDED_VAL_COUNT:", len(excl_val))
    print("EXCLUDED_VAL_REASONS:", Counter((r["document_category"], r["authenticity_label"], r["capture_type"], r.get("grouping_verification_status")) for r in excl_val))

    # 2. Compute dHash64 for all development rows (train + val only)
    n = len(dev)
    dhs = [dhash64(ROOT / r["file_path"]) for r in dev]

    # 3. Union-Find grouping on development rows ONLY
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    by_key = defaultdict(list)
    for i, r in enumerate(dev):
        for kcol in ("source_document_id", "verified_group_id", "sha256_jpeg95", "SHA256"):
            v = r.get(kcol)
            if v:
                by_key[(kcol, v)].append(i)
    for idxs in by_key.values():
        for j in idxs[1:]:
            union(idxs[0], j)

    # Perceptual near-duplicate grouping: Gov ID <= 10, Supporting Doc <= 4
    for i in range(n):
        ci = dev[i]["document_category"]
        di = dhs[i]
        for j in range(i + 1, n):
            thresh = 10 if (ci == "government_id" and dev[j]["document_category"] == "government_id") else 4
            if (di ^ dhs[j]).bit_count() <= thresh:
                union(i, j)

    groups = defaultdict(list)
    for i, r in enumerate(dev):
        gid = f"devgrp_{find(i):04d}"
        r["dev_verified_group_id"] = gid
        groups[gid].append(i)

    # 4. Group-stratified 80/20 (train/val) split across (document_category, authenticity_label, capture_type)
    strata = defaultdict(list)
    for gid, idxs in groups.items():
        maj = Counter((dev[i]["document_category"], dev[i]["authenticity_label"], dev[i]["capture_type"]) for i in idxs).most_common(1)[0][0]
        strata[maj].append((gid, idxs))

    for stratum, glist in sorted(strata.items()):
        glist.sort(key=lambda t: (len(t[1]), t[0]))
        tot = sum(len(t[1]) for t in glist)
        target_val = max(1, round(tot * 0.20)) if tot >= 5 else 0
        val_cnt = 0
        for gid, idxs in glist:
            sz = len(idxs)
            if val_cnt < target_val and (val_cnt + sz <= target_val + 2 or val_cnt == 0):
                sp = "val"
                val_cnt += sz
            else:
                sp = "train"
            for i in idxs:
                dev[i]["split"] = sp
                dev[i]["conservative_val_eligible"] = "True" if sp == "val" else "False"

    # 5. Refine placeholder *_N/A template_id honestly (no fabricated provider names)
    for r in dev:
        tid = r.get("template_id") or ""
        if tid.endswith("_N/A") or not tid:
            r["template_id"] = f"{r['document_category']}_{r['capture_type'].lower()}_layout_unverified"

    # 6. Verify ZERO train-vs-val leakage
    c_sha = c_src = c_grp = c_gov10 = c_supp4 = 0
    for i in range(n):
        for j in range(i + 1, n):
            if dev[i]["split"] != dev[j]["split"]:
                if dev[i]["sha256_jpeg95"] == dev[j]["sha256_jpeg95"]:
                    c_sha += 1
                if dev[i]["source_document_id"] and dev[i]["source_document_id"] == dev[j]["source_document_id"]:
                    c_src += 1
                if dev[i]["dev_verified_group_id"] == dev[j]["dev_verified_group_id"]:
                    c_grp += 1
                dist = (dhs[i] ^ dhs[j]).bit_count()
                if dev[i]["document_category"] == "government_id" and dev[j]["document_category"] == "government_id":
                    if dist <= 10:
                        c_gov10 += 1
                elif dist <= 4:
                    c_supp4 += 1

    print(f"DEV_GROUPS: {len(groups)} | LEAKAGE: sha={c_sha}, src={c_src}, grp={c_grp}, gov_h10={c_gov10}, supp_h4={c_supp4}")

    tr_new = [r for r in dev if r["split"] == "train"]
    va_new = [r for r in dev if r["split"] == "val"]
    print(f"PROPOSED_SPLITS: train={len(tr_new)}, val={len(va_new)}, test_untouched={len(test_rows)}")
    print("VAL_BY_CAT_AUTH:", dict(Counter((r["document_category"], r["authenticity_label"]) for r in va_new)))
    print("VAL_BY_CAPTURE:", dict(Counter((r["document_category"], r["capture_type"]) for r in va_new)))

    # Write proposed manifest (test rows copied verbatim with dev_verified_group_id='')
    for r in test_rows:
        r["dev_verified_group_id"] = ""
    all_out = dev + test_rows
    fields = list(all_out[0].keys())
    with OUT_MANIFEST.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(all_out)

    summary = {
        "train_count": len(tr_new),
        "val_count": len(va_new),
        "test_untouched_count": len(test_rows),
        "dev_unique_groups": len(groups),
        "leakage": {"sha256": c_sha, "source_id": c_src, "group": c_grp, "gov_dhash_le_10": c_gov10, "supp_dhash_le_4": c_supp4},
        "val_by_cat_auth": {f"{k[0]}|{k[1]}": v for k, v in sorted(Counter((r["document_category"], r["authenticity_label"]) for r in va_new).items())},
        "val_by_capture": {f"{k[0]}|{k[1]}": v for k, v in sorted(Counter((r["document_category"], r["capture_type"]) for r in va_new).items())},
    }
    OUT_SUMMARY.write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

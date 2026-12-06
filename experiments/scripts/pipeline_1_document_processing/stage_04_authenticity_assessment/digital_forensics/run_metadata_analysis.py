"""Pipeline 1 — Stage 5C: Metadata Analysis CLI (missing metadata -> NOT_APPLICABLE)."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from PIL import Image, ExifTags

def analyze_metadata(image_path: str | Path) -> dict:
    p = Path(image_path)
    with Image.open(p) as im:
        exif = im.getexif()
        fmt = (im.format or p.suffix.lstrip(".")).upper()
    if not exif:
        return {"stage": "STAGE_5C_METADATA", "status": "NOT_APPLICABLE", "format": fmt, "fields_found": 0}
    parsed = {ExifTags.TAGS.get(k, str(k)): str(v)[:120] for k, v in exif.items() if k in (271, 272, 274, 305, 306)}
    return {"stage": "STAGE_5C_METADATA", "status": "OK" if parsed else "NOT_APPLICABLE", "format": fmt, "fields_found": len(parsed), "metadata_summary": parsed}

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    args = ap.parse_args()
    print(json.dumps(analyze_metadata(args.image), indent=2))

if __name__ == "__main__":
    main()

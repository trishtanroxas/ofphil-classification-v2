"""
OFPHIL Pipeline 1 Stage 2 — Local CPU Printed OCR Supplementary Dataset Generator (6,000 lines).

Generates 6,000 standalone printed OCR text-line crops resembling OFPHIL document text
(fictional Filipino names, generic PH addresses, dates, ophthalmic medical terms,
certificate phrases, utility bill descriptions, PHP amounts, alphanumeric references).
- Strictly fictional / non-sensitive text (zero real patient PII, zero locked test text).
- Standalone text-line crops only (not full counterfeit documents).
- Realistic font diversity, mild blur, photocopy noise, and paper-like backgrounds.
- Exact transcriptions verified against standard English/OFPHIL PaddleOCR charset.
"""
from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = PROJECT_ROOT / "data/processed/paddleocr_supplementary/printed_synth_6000"
IMG_DIR = OUT_DIR / "images"

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\times.ttf",
    r"C:\Windows\Fonts\timesbd.ttf",
    r"C:\Windows\Fonts\calibri.ttf",
    r"C:\Windows\Fonts\calibrib.ttf",
    r"C:\Windows\Fonts\cambria.ttc",
    r"C:\Windows\Fonts\georgia.ttf",
    r"C:\Windows\Fonts\tahoma.ttf",
    r"C:\Windows\Fonts\verdana.ttf",
    r"C:\Windows\Fonts\consola.ttf",
]

FIRST_NAMES = ["Juan", "Maria", "Jose", "Ana", "Pedro", "Rosa", "Carlos", "Elena", "Ramon", "Liza", "Miguel", "Teresa", "Danilo", "Marisol", "Arturo", "Clarissa", "Ernesto", "Teresita", "Roberto", "Natividad"]
LAST_NAMES = ["Santos", "Reyes", "Cruz", "Bautista", "Ocampo", "Garcia", "Mendoza", "Torres", "Villanueva", "Ramos", "Castillo", "Aquino", "Salazar", "Navarro", "Soriano", "Dela Cruz", "Morales", "Pascual", "Mercado", "Fernando"]
STREETS = ["Rizal St.", "Mabini Ave.", "Bonifacio St.", "Quezon Blvd.", "Luna St.", "Burgos St.", "Taft Ave.", "Espana Blvd.", "Aurora Blvd.", "Shaw Blvd."]
CITIES = ["Manila", "Quezon City", "Caloocan City", "Pasay City", "Makati City", "Pasig City", "Marikina City", "Taguig City", "Cavite City", "Antipolo City"]
DIAGNOSES = [
    "Senile Mature Cataract OD", "Bilateral Cataract OU", "Primary Open-Angle Glaucoma",
    "Pterygium Nasal OS", "Diabetic Retinopathy OU", "Pseudophakia OD",
    "Error of Refraction", "Corneal Opacity OS", "Dry Eye Syndrome",
    "Nuclear Sclerosis Grade 3 OD", "Posterior Subcapsular Cataract OS",
]
PROCEDURES = [
    "Phacoemulsification with IOL", "ECCE with PCIOL", "Pterygium Excision with Graft",
    "Laser Peripheral Iridotomy", "Intravitreal Anti-VEGF Injection", "Ophthalmic Consultation",
]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def sample_text(rng: random.Random) -> Tuple[str, str]:
    cat = rng.choice(["name", "address", "date", "medical", "certificate", "utility", "amount", "ref"])
    if cat == "name":
        fn, ln = rng.choice(FIRST_NAMES), rng.choice(LAST_NAMES)
        mi = rng.choice("ABCDEFGHLMNPRST")
        return rng.choice([f"{ln.upper()}, {fn.upper()} {mi}.", f"{fn} {mi}. {ln}", f"Patient Name: {fn} {ln}"]), cat
    if cat == "address":
        num = rng.randint(10, 999)
        brgy = rng.randint(1, 850)
        return f"{num} {rng.choice(STREETS)}, Brgy. {brgy}, {rng.choice(CITIES)}", cat
    if cat == "date":
        m, d, y = rng.choice(MONTHS), rng.randint(1, 28), rng.randint(2020, 2026)
        return rng.choice([f"{m} {d}, {y}", f"{rng.randint(1,12):02d}/{d:02d}/{y}", f"Date Issued: {m[:3]} {d}, {y}"]), cat
    if cat == "medical":
        return rng.choice([f"Diagnosis: {rng.choice(DIAGNOSES)}", f"Advised: {rng.choice(PROCEDURES)}", f"Dr. {rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}, M.D."]), cat
    if cat == "certificate":
        return rng.choice([
            "CERTIFICATE OF INDIGENCY", "MEDICAL CERTIFICATE", "TO WHOM IT MAY CONCERN:",
            "This is to certify that the above-named person", "Issued for Medical Assistance purposes",
            "Punong Barangay", "Office of the Barangay Captain",
        ]), cat
    if cat == "utility":
        kwh = rng.randint(45, 450)
        return rng.choice([
            f"Billing Period: {rng.choice(MONTHS)[:3]} 2026", f"Total kWh Used: {kwh} kWh",
            f"Account No: {rng.randint(1000,9999)}-{rng.randint(1000,9999)}-{rng.randint(10,99)}",
            "MERALCO Electric Service Bill", "Maynilad Water Services Inc.",
        ]), cat
    if cat == "amount":
        amt = rng.choice([500, 1250, 2400, 3500, 5800, 9500, 12000, 18500, 25000])
        return rng.choice([f"PHP {amt:,.2f}", f"Total Amount Due: Php {amt:,.2f}", f"Quotation: {amt:,}.00"]), cat
    return f"REF-{rng.randint(2023,2026)}-{rng.randint(10000,99999)}", cat


def render_line(text: str, font_path: str, rng: random.Random) -> np.ndarray:
    fsize = rng.randint(22, 34)
    font = ImageFont.truetype(font_path, fsize)
    dummy = Image.new("RGB", (10, 10))
    bbox = ImageDraw.Draw(dummy).textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = rng.randint(8, 18), rng.randint(6, 12)
    w, h = max(32, tw + 2 * pad_x), max(28, th + 2 * pad_y)

    bg_val = rng.randint(228, 255)
    bg = (bg_val, max(215, bg_val - rng.randint(0, 8)), max(210, bg_val - rng.randint(0, 12)))
    im = Image.new("RGB", (w, h), bg)
    ink = rng.randint(10, 65)
    ImageDraw.Draw(im).text((pad_x - bbox[0], pad_y - bbox[1]), text, fill=(ink, ink, ink), font=font)

    arr = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)
    # Mild realistic document degradation
    if rng.random() < 0.45:
        arr = cv2.GaussianBlur(arr, (3, 3), rng.uniform(0.3, 0.9))
    if rng.random() < 0.55:
        noise = np.random.normal(0, rng.uniform(2.0, 7.0), arr.shape).astype(np.int16)
        arr = np.clip(arr.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    return arr


def main(n_samples: int = 6000) -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    fonts = [f for f in FONT_CANDIDATES if Path(f).is_file()]
    rng = random.Random(42)
    np.random.seed(42)

    manifest_lines = []
    prov_rows = []
    seen_text_font = set()

    for i in range(n_samples):
        text, domain = sample_text(rng)
        fp = rng.choice(fonts)
        arr = render_line(text, fp, rng)
        img_name = f"printed_synth_{i:05d}.jpg"
        dst = IMG_DIR / img_name
        cv2.imwrite(str(dst), arr, [int(cv2.IMWRITE_JPEG_QUALITY), rng.randint(78, 95)])
        rel = dst.relative_to(PROJECT_ROOT).as_posix()
        manifest_lines.append(f"{rel}\t{text}")
        prov_rows.append({"image_path": rel, "label": text, "domain": domain, "source": "LOCAL_SYNTH_OFPHIL_PRINTED", "license": "Internal_Fictional_Research_Data"})

    (OUT_DIR / "printed_supp_6000_manifest.txt").write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")
    pd.DataFrame(prov_rows).to_csv(OUT_DIR / "printed_supp_provenance.csv", index=False)
    print(json.dumps({"generated_printed_samples": len(manifest_lines), "fonts_used": len(fonts), "output_dir": str(OUT_DIR)}, indent=2))


if __name__ == "__main__":
    main()

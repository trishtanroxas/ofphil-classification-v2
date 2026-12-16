"""OCR Post-Processing and Document-Specific Structured Field Extraction for OFPHIL Pipeline 1.

Responsibilities:
- Unicode & whitespace normalization + verified UTF-8 mojibake repair (e.g., ParaÃ±aque -> Parañaque)
- Label-aware, format-validated field extraction for:
  - Government-Issued ID (Driver's License, PhilID/ePhilID, Passport, UMID)
  - Certificate of Indigency (excluding barangay officials / signatories as beneficiary)
  - Electricity / Water Bills
  - Medical Certificate
- Preserves raw OCR text, engine provenance, and field-level extraction status
  ('Extracted', 'Uncertain', 'Not Extracted') without inventing missing values.
"""
from __future__ import annotations

import difflib
import re
import unicodedata
from typing import Any, Dict, List, Optional

_OCR_PHRASE_FIXES = (
    (r"\bOphtha\s*Jological\b", "Ophthalmological"),
    (r"\bof\s+tl\s+Phils\b", "of the Phils"),
    (r"\bCERTIICATE\b", "CERTIFICATE"),
    (r"\bCERTIFlCATE\b", "CERTIFICATE"),
    (r"\[\s*have\s+examined\b", "I have examined"),
    (r"\bhelshe\b", "he/she"),
    (r"\bfound\s+to\s+%?ul\s+of\s+have\b", "found to have"),
    (r"\bOphthalmolagist\b", "Ophthalmologist"),
    (r"\bOphxnalmoloey\b", "Ophthalmology"),
    (r"\bIndigancy\b", "Indigency"),
    (r"\bBarangey\b", "Barangay"),
    (r"\bMeralc0\b", "Meralco"),
    (r"\bMayni1ad\b", "Maynilad"),
    (r"\bGiven\s+Nares\b", "Given Names"),
    (r"\bMiddle\s+Nare\b", "Middle Name"),
    (r"\bIARCH\b", "MARCH"),
    (r"\bJANUARV\b", "JANUARY"),
    (r"\bFEBRUARV\b", "FEBRUARY"),
    (r"\bAPRI1\b", "APRIL"),
    (r"\b0CTOBER\b", "OCTOBER"),
    (r"\bN0VEMBER\b", "NOVEMBER"),
    (r"\bCITYNCR\b", "CITY, NCR"),
)

_DOMAIN_VOCAB = {
    "ophthalmological", "ophthalmologist", "ophthalmology", "foundation", "philippines",
    "accredited", "medical", "certificate", "concern", "certify", "examined", "patient",
    "diagnosis", "advised", "treatment", "surgery", "cataract", "glaucoma", "pterygium",
    "retinopathy", "conjunctivitis", "astigmatism", "strabismus", "attending", "physician",
    "license", "indigency", "barangay", "resident", "financial", "assistance", "hospital",
    "electricity", "billing", "statement", "account", "previous", "current", "reading",
    "kilowatt", "amount", "republic", "identification", "government", "municipal", "welfare",
}

_CONSONANT_RUN_RE = re.compile(r"[bcdfghjklmnpqrstvwxyz]{5,}", re.IGNORECASE)
_MIXED_ALNUM_WORD_RE = re.compile(r"[A-Za-z]+\d+[A-Za-z]+|\d+[A-Za-z]{2,}")
_STRAY_SYM_RE = re.compile(r"[A-Za-z][_%(\[\{][A-Za-z]")


def is_gibberish_value(val: str) -> bool:
    """Detect unreadable handwritten/OCR gibberish tokens so they are flagged for manual review."""
    if not val:
        return True
    s = val.strip()
    if len(s) < 2:
        return True
    if _STRAY_SYM_RE.search(s):
        return True
    tokens = [t.strip(".,;:'\"()-") for t in s.split() if t.strip(".,;:'\"()-")]
    if not tokens:
        return True
    bad = 0
    for tok in tokens:
        # Allow pure numbers, dates, and peso amounts
        if re.fullmatch(r"[₱P]?\d[\d,./:-]*", tok):
            continue
        if _MIXED_ALNUM_WORD_RE.search(tok):
            bad += 1
            continue
        if _CONSONANT_RUN_RE.search(tok):
            bad += 1
            continue
        letters = re.sub(r"[^A-Za-z]", "", tok)
        if len(letters) >= 4:
            vowels = sum(1 for ch in letters.lower() if ch in "aeiouy")
            if vowels / len(letters) < 0.20:
                bad += 1
                continue
            # Weird internal camelCase like SppP or MDJppeo
            if sum(1 for i in range(1, len(letters)) if letters[i].isupper() and letters[i - 1].islower()) >= 2:
                bad += 1
                continue
    return (bad / len(tokens)) >= 0.50


def autocorrect_ocr_text(txt: str) -> str:
    """Apply deterministic phrase-level and conservative fuzzy domain auto-correction."""
    for pat, repl in _OCR_PHRASE_FIXES:
        txt = re.sub(pat, repl, txt, flags=re.IGNORECASE)

    def _fix_word(m: re.Match[str]) -> str:
        w = m.group(0)
        low = w.lower()
        if len(w) < 6 or low in _DOMAIN_VOCAB:
            return w
        matches = difflib.get_close_matches(low, _DOMAIN_VOCAB, n=1, cutoff=0.84)
        if not matches:
            return w
        corr = matches[0]
        if w.isupper():
            return corr.upper()
        if w[0].isupper():
            return corr.capitalize()
        return corr

    return re.sub(r"\b[A-Za-z]{6,}\b", _fix_word, txt)

_OFFICER_RE = re.compile(
    r"\b(punong\s+barangay|barangay\s+captain|barangay\s+chairman|secretary|kagawad|mayor|officer|hon\.?)\b",
    re.IGNORECASE,
)
_LABEL_NOISE_RE = re.compile(
    r"\b(last\s*name|first\s*name|middle\s*name|nationality|sex|weight|height|blood\s*type|eyes\s*color|restrictions|conditions|agency\s*code|dl\s*codes)\b",
    re.IGNORECASE,
)
_DATE_RE = re.compile(
    r"\b(\d{4}[-/]\d{2}[-/]\d{2}|\d{2}[-/]\d{2}[-/]\d{4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4}|\d{1,2}(?:st|nd|rd|th)?\s+day\s+of\s+[A-Za-z]+,?\s+\d{4})\b",
    re.IGNORECASE,
)


def normalize_ocr_text(raw_text: str) -> str:
    """Normalize Unicode, repair common UTF-8 mojibake, and clean whitespace."""
    if not raw_text:
        return ""
    txt = raw_text
    # Verified mojibake repair (e.g. ParaÃ±aque -> Parañaque)
    for bad, good in (("Ã±", "ñ"), ("Ã‘", "Ñ"), ("â€“", "-"), ("â€”", "-"), ("â€™", "'")):
        txt = txt.replace(bad, good)
    txt = unicodedata.normalize("NFKC", txt)
    txt = autocorrect_ocr_text(txt)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in txt.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def mask_id_number(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    clean = re.sub(r"\s+", "", raw.strip())
    if len(clean) < 5:
        return None
    return ("•" * max(4, len(clean) - 4)) + clean[-4:]


def _field(label: str, value: Optional[str], engine: str, status: Optional[str] = None) -> Dict[str, Any]:
    if value and value.strip():
        clean_val = value.strip()
        # Reject unreadable handwritten/OCR gibberish rather than presenting garbage as extracted
        if label not in {"ID Number", "Masked ID Number", "ID Type", "Account Number", "Document Type", "Expiration Date"} and is_gibberish_value(clean_val):
            return {
                "label": label,
                "value": "Requires Manual Review (Unreadable Text)",
                "extraction_status": "Uncertain",
                "validation_status": "Requires Manual Review",
                "source_engine": engine,
            }
        return {
            "label": label,
            "value": clean_val,
            "extraction_status": status or "Extracted",
            "validation_status": "Not Evaluated",
            "source_engine": engine,
        }
    return {
        "label": label,
        "value": "Not Extracted",
        "extraction_status": status or "Not Extracted",
        "validation_status": "Not Extracted",
        "source_engine": engine,
    }


def extract_structured_fields(
    canonical_category: Optional[str],
    raw_text: str,
    source_engine: str = "PaddleOCR",
) -> Dict[str, Any]:
    """Extract document-specific validated fields without inventing missing information."""
    cleaned = normalize_ocr_text(raw_text)
    cat = (canonical_category or "").lower()
    fields: List[Dict[str, Any]] = []

    if cat == "government_id" or "id" in cat or "license" in cat or "passport" in cat:
        id_type = None
        if re.search(r"driver'?s?\s+license|land\s+transportation\s+office|lto", cleaned, re.I):
            id_type = "Driver's License"
        elif re.search(r"ephilid", cleaned, re.I):
            id_type = "ePhilID"
        elif re.search(r"philippine\s+identification|pambansang\s+pagkakakilanlan|philsys|philid", cleaned, re.I):
            id_type = "Philippine National ID"
        elif re.search(r"passport", cleaned, re.I):
            id_type = "Passport"
        elif re.search(r"umid|unified\s+multi", cleaned, re.I):
            id_type = "UMID"
        elif re.search(r"philhealth|philippine\s+health", cleaned, re.I):
            id_type = "PhilHealth ID"
        elif re.search(r"senior\s+citizen|osca", cleaned, re.I):
            id_type = "Senior Citizen ID"
        elif re.search(r"voter'?s?\s+id|comelec", cleaned, re.I):
            id_type = "Voter's ID"
        elif re.search(r"postal\s+id|phlpost", cleaned, re.I):
            id_type = "Postal ID"

        # Full name: support PhilID bilingual inline fields, LTO card, and standard labeled formats
        name_val = None
        m_ph_last = re.search(
            r"(?:apelyido\s*/?\s*)?last\s*name\s*[:\-]?\s*([A-Z][A-Z\s.'-]{1,35}?)(?=\s+(?:mga\s+pangalan|given\s+na|first\s+name|gitnang|middle)|\n|$)",
            cleaned,
            re.I,
        )
        m_ph_given = re.search(
            r"(?:mga\s+pangalan\s*/?\s*)?given\s+na[mr]es?\s*[:\-]?\s*([A-Z][A-Z\s.'-]{1,45}?)(?=\s+(?:gitnang|middle\s+na|petsa|date\s+of\s+birth)|\n|$)",
            cleaned,
            re.I,
        )
        m_ph_mid = re.search(
            r"(?:gitnang\s+apelyido\s*/?\s*)?middle\s+na[mr]es?\s*[:\-]?\s*([A-Z][A-Z\s.'-]{1,35}?)(?=\s+(?:petsa|date\s+of\s+birth|tirahan|address|sex|kasarian)|\n|$)",
            cleaned,
            re.I,
        )
        if m_ph_last and m_ph_given:
            parts = [m_ph_given.group(1).strip(" ,.")]
            if m_ph_mid:
                parts.append(m_ph_mid.group(1).strip(" ,."))
            parts.append(m_ph_last.group(1).strip(" ,."))
            name_val = " ".join(p for p in parts if p)
        if not name_val:
            for pat in (
                r"DRIVER'?S?\s+LICENSE\s+([A-Z][A-Z, .'-]{4,60}?)\s+Last\s*Name",
                r"(?:last\s*name\s*,?\s*first\s*name[^\n]*\n)([A-Z][A-Za-z, .'-]{4,60})",
                r"(?:full\s*name|name)\s*[:\-]\s*([A-Z][A-Za-z, .'-]{4,60})",
            ):
                m = re.search(pat, cleaned, re.I)
                if m:
                    cand = m.group(1).strip(" ,.")
                    if len(cand) >= 4 and not _LABEL_NOISE_RE.search(cand) and not _OFFICER_RE.search(cand):
                        name_val = cand
                        break

        # Dates: support PhilID ('Petsa ng Kapanganakan/Date of Birth'), LTO columnar, and standard labels
        dob_val = None
        exp_val = None
        exp_status = None
        m_dob = re.search(r"(?:petsa\s+ng\s+kapanganakan\s*/?\s*)?(?:date\s+of\s+birth|birth\s*date|dob)[^\n]{0,60}?" + _DATE_RE.pattern, cleaned, re.I)
        if m_dob:
            dob_val = m_dob.group(1)
        m_exp = re.search(r"(?:expiration\s+date|valid\s+until|expiry)[^\n]{0,60}?" + _DATE_RE.pattern, cleaned, re.I)
        if m_exp:
            exp_val = m_exp.group(1)
        if dob_val and exp_val and dob_val == exp_val:
            exp_val = None
        if not exp_val and id_type in {"Philippine National ID", "ePhilID"}:
            exp_val = "Not Applicable (Lifetime Validity)"
            exp_status = "Extracted"

        # Address: LTO layout, explicit Tirahan/Address label, or PhilID segment immediately after DOB
        addr_val = None
        m_addr_lto = re.search(
            r"(?:\d\.\d{2}\s+)([0-9A-Za-z, .'-]{5,80}?)\s+Address\s+([0-9A-Za-z, .'-]{3,80}?)(?=\s+License\s*No\.?|\n|$)",
            cleaned,
            re.I,
        )
        if m_addr_lto:
            addr_val = f"{m_addr_lto.group(1).strip(' ,')}, {m_addr_lto.group(2).strip(' ,')}"
        else:
            m_addr = re.search(r"(?:tirahan\s*/?\s*address|address)\s*[:\-]?\s*([^\n]{6,120}?)(?=\s+License\s*No\.?|\n|$)", cleaned, re.I)
            if m_addr:
                cand = m_addr.group(1).strip(" ,")
                if not _LABEL_NOISE_RE.search(cand):
                    addr_val = cand
        if not addr_val and dob_val:
            # PhilID fallback: address appears immediately after Date of Birth on the card
            m_after_dob = re.search(
                re.escape(dob_val) + r"\s+(?:[A-Za-z]{1,4}\s+)?([0-9A-Za-z][0-9A-Za-z,.; '\-]{8,120})",
                cleaned,
                re.I,
            )
            if m_after_dob:
                cand = m_after_dob.group(1).split("\n")[0].strip(" ,.;")
                if re.search(r"\b(?:city|quezon|manila|makati|pasig|pasay|taguig|caloocan|ncr|brgy|barangay|st\.?|street|ave|avenue|zone|district|province|metro)\b", cand, re.I):
                    addr_val = cand

        # License / ID number: explicit label OR 16-digit PhilSys PCN (XXXX-XXXX-XXXX-XXXX)
        id_no = None
        m_pcn = re.search(r"\b(\d{4}[-\s]\d{4}[-\s]\d{4}[-\s]\d{4})\b", cleaned)
        if m_pcn:
            id_no = mask_id_number(m_pcn.group(1))
        else:
            m_id = re.search(
                r"(?:license\s*no\.?|id\s*no\.?|crn|pcn|passport\s*no\.?)[^\n]{0,60}?\b([A-Z]\d{2}-\d{2}-\d{6}|[A-Z0-9\-]{7,24})\b",
                cleaned,
                re.I,
            )
            if m_id and re.search(r"\d{4,}", m_id.group(1)):
                id_no = mask_id_number(m_id.group(1))

        fields = [
            _field("Full Name", name_val, source_engine),
            _field("Date of Birth", dob_val, source_engine),
            _field("Address", addr_val, source_engine),
            _field("ID Type", id_type, source_engine),
            _field("Masked ID Number", id_no, source_engine),
            _field("Expiration Date", exp_val, source_engine, status=exp_status),
        ]

    elif cat == "certificate_of_indigency" or "indigency" in cat:
        beneficiary = None
        _honorific_noise = re.compile(r"^(?:mr\.?|ms\.?|mrs\.?|ims\.?|mr\.?\s*/?\s*ms\.?|mr\s+ims\.?)\s*$", re.I)
        for pat in (
            r"(?:certify\s+that|granted\s+to|issued\s+to)\s+(?:mr\.?\s*/?\s*ms\.?|mr\s+ims\.?|mr\.?|ms\.?|mrs\.?|ims\.?)?\s*([A-Z0-9a-z.\s,'-]{4,90}?)(?:,|\s+of\s+legal|\s+is\s+a|\s+a\s+(?:bonafide\s+)?resident|\s+residing\s+at|\n)",
            r"(?:nagpapatunay[^\n]{0,30}?na\s+si)\s+([A-Z][A-Za-z0-9.\s,'-]{4,60}?)(?:,|\s+nasa\s+hustong|\s+ay\s+|\n)",
            r"([A-Z]{2,}(?:\s+[A-Z0-9]\.?)?\s+[A-Z]{2,}(?:\s+[A-Z]{2,})?)\s*,?\s+(?:of\s+legal|nasa\s+hustong)",
            r"beneficiary\s*[:\-]\s*([^\n]{4,60})",
        ):
            m = re.search(pat, cleaned, re.I)
            if m and not _OFFICER_RE.search(m.group(1)):
                cand = re.sub(r"^(?:mr\.?\s*/?\s*ms\.?|mr\s+ims\.?|mr\.?|ms\.?|mrs\.?|ims\.?)\s+", "", m.group(1).strip(" ,."), flags=re.I).strip(" ,.")
                # Auto-correct common OCR digit-for-letter middle initial (e.g., "ALBERTO 0. DIZON" -> "ALBERTO O. DIZON")
                cand = re.sub(r"\b0\.", "O.", cand)
                cand = re.sub(r"\b1\.", "I.", cand)
                # Strip leading address/boilerplate bleed-in (e.g., "a postal address of 1065 Cristobal ALBERTO O. DIZON")
                if re.search(r"\b(?:postal\s+address|address\s+of|residing\s+at|resident\s+of)\b|\d{2,}", cand, re.I):
                    m_caps = re.search(r"\b([A-Z]{2,}(?:\s+[A-Z]\.?)?\s+[A-Z]{2,}(?:\s+[A-Z]{2,})?)\b", cand)
                    if m_caps:
                        cand = m_caps.group(1).strip(" ,.-")
                    else:
                        cand = re.sub(r"^.*?(?:\b(?:postal\s+address|address\s+of|residing\s+at|resident\s+of)\b(?:\s+of)?\s*|\b\d+[A-Za-z]?\s+[A-Za-z]+\s+)", "", cand, flags=re.I).strip(" ,.-")
                # Strip trailing narrative phrases (e.g. "a resident", "residing at", "with postal address")
                cand = re.sub(r"\b(?:a\s+bonafide\s+resident|a\s+resident|resident\s+of|residing\s+at|with\s+postal|of\s+legal|nasa\s+hustong).*$", "", cand, flags=re.I).strip(" ,.-")
                alpha_words = [w for w in re.findall(r"[A-Za-z]{2,}", cand) if not _honorific_noise.match(w)]
                if len(alpha_words) >= 2 and not _honorific_noise.match(cand):
                    beneficiary = cand
                    break

        purpose = None
        purpose_status = None
        _generic_purpose_re = re.compile(r"\b(?:whatever\s+(?:legal\s+)?purpose|any\s+legal\s+purpose|legal\s+purpose\s+it\s+may\s+serve)\b", re.I)
        # 1. Prioritize specific assistance / medical / financial needs
        m_spec = re.search(
            r"\b((?:medical|financial|hospital|hospitalization|surgical|surgery|eye\s+treatment|eye\s+operation|cataract|charity|burial|educational|dswd|pcso|aics|social\s+welfare|guarantee\s+letter|medication|laboratory|check[\-\s]?up)\s*(?:assistance|aid|support|requirement[s]?|purpose[s]?|needs?)?)\b",
            cleaned,
            re.I,
        )
        if m_spec:
            purpose = m_spec.group(1).strip(" .").title()
        else:
            for pat in (
                r"(?:purpose\s*[:\-]\s*)([^\n.]{6,120})",
                r"(?:issued\s+upon\s+the\s+request[^\n.]{0,60}?(?:for|para\s+sa)\s+)([^\n.]{6,120})",
            ):
                m = re.search(pat, cleaned, re.I)
                if m:
                    cand_p = m.group(1).strip(" .")
                    if not _generic_purpose_re.search(cand_p):
                        purpose = cand_p
                        break
        if not purpose and _generic_purpose_re.search(cleaned):
            purpose = "Not Specified (Generic Legal Purpose Only)"
            purpose_status = "Uncertain"

        date_issued = None
        m_dt = re.search(r"(?:issued|given|date\s+issued|petsa)[^\n]{0,30}?" + _DATE_RE.pattern, cleaned, re.I)
        if m_dt:
            date_issued = m_dt.group(1)

        fields = [
            _field("Beneficiary Name", beneficiary, source_engine),
            _field("Purpose", purpose, source_engine, status=purpose_status),
            _field("Date Issued", date_issued, source_engine),
        ]

    elif cat in ("electricity_bill", "water_bill") or "bill" in cat:
        m_acct = re.search(r"(?:account\s+name|customer\s+name|name)\s*[:\-]\s*([^\n]{3,60})", cleaned, re.I)
        m_addr = re.search(r"(?:service\s+address|address)\s*[:\-]\s*([^\n]{6,100})", cleaned, re.I)
        m_per = re.search(r"(?:billing\s+period|bill\s+period|statement\s+date)\s*[:\-]\s*([^\n]{5,60})", cleaned, re.I)
        fields = [
            _field("Account Holder", m_acct.group(1) if m_acct else None, source_engine),
            _field("Service Address", m_addr.group(1) if m_addr else None, source_engine),
            _field("Billing Period", m_per.group(1) if m_per else None, source_engine),
        ]

    elif cat == "medical_certificate" or "medical" in cat:
        # Patient Name: labeled or narrative ("have examined <NAME>, and he/she was found...")
        m_pat = re.search(
            r"(?:patient\s*name|name)\s*[:\-]\s*([^\n]{3,60})"
            r"|have\s+examined\s+([A-Z][A-Za-z.,'\-\s]{3,60}?)(?:\s*_*\s*,?\s*(?:and\s+)?(?:he/she|he\s*/\s*she|she|he)\s+was\s+found|\s+aged|\n|$)",
            cleaned,
            re.I,
        )
        pat_val = (m_pat.group(1) or m_pat.group(2)).strip(" _.,") if m_pat else None

        # Diagnosis: labeled or narrative ("found to have <DIAGNOSIS>")
        m_diag = re.search(
            r"(?:diagnosis|impression)\s*[:\-]\s*([^\n]{3,120})"
            r"|found\s+to\s+have\s+([A-Za-z0-9][A-Za-z0-9.,/()\-\s]{2,120}?)(?:\s*(?:He\s*/\s*She|He/She|She|He)\s+is\s+therefore|\n|$)",
            cleaned,
            re.I,
        )
        diag_val = (m_diag.group(1) or m_diag.group(2)).strip(" _.,") if m_diag else None

        # Date Issued: standard date or OCR-noisy date after Date:
        m_dt = re.search(r"(?:date\s+issued|date)\s*[:\-]?\s*" + _DATE_RE.pattern, cleaned, re.I)
        if not m_dt:
            m_dt = re.search(r"(?:date\s+issued|date)\s*[:\-]?\s*([A-Za-z0-9.,/\-]{4,24}20\d{2})", cleaned, re.I)
        dt_val = m_dt.group(1).strip(" .") if m_dt else None

        # Attending Physician: labeled, Dr. prefix, or M.D. suffix
        m_doc = re.search(
            r"(?:attending\s+physician|physician|doctor)\s*[:\-]\s*([^\n]{3,60})"
            r"|(Dr\.?\s+[A-Z][A-Za-z.\s'-]{3,50})"
            r"|([A-Z][A-Za-z.\s'-]{3,50},?\s*M\.?D\.?)",
            cleaned,
            re.I,
        )
        doc_name = (m_doc.group(1) or m_doc.group(2) or m_doc.group(3)).strip(" _.,") if m_doc else None
        fields = [
            _field("Patient Name", pat_val, source_engine),
            _field("Diagnosis", diag_val, source_engine),
            _field("Date Issued", dt_val, source_engine),
            _field("Attending Physician", doc_name, source_engine),
        ]

    missing_required = [f["label"] for f in fields if f["extraction_status"] != "Extracted"]
    return {
        "normalized_text": cleaned,
        "fields": fields,
        "missing_fields": missing_required,
        "fallback_recommended": len(missing_required) > 0,
        "fallback_executed": False,
        "source_engine": source_engine,
    }


_EASYOCR_READER = None


def _get_easyocr_reader():
    global _EASYOCR_READER
    if _EASYOCR_READER is None:
        import easyocr  # type: ignore
        _EASYOCR_READER = easyocr.Reader(["en"], gpu=False, verbose=False)
    return _EASYOCR_READER


def run_targeted_easyocr_fallback(
    img_bgr: Any,
    canonical_category: Optional[str],
    primary_post: Dict[str, Any],
) -> Dict[str, Any]:
    """Execute hybrid secondary recognition when required fields are missing.

    Routing order:
      1. Optional Google Cloud Vision API (DOCUMENT_TEXT_DETECTION) ONLY when explicitly
         enabled and configured via backend environment variables.
      2. Offline EasyOCR fallback when cloud OCR is disabled, unavailable, or leaves fields missing.
    Preserves primary PaddleOCR values and only fills missing/uncertain fields when
    secondary OCR produces a format-validated candidate. Never invents values.
    """
    if not primary_post.get("fallback_recommended") or img_bgr is None:
        return primary_post

    # Optional Cloud OCR (disabled by default until institutional authorization & credentials are configured)
    try:
        from app.services.document_screening.ocr.google_vision_adapter import google_vision_adapter
        if google_vision_adapter.is_configured():
            gcv = google_vision_adapter.recognize_region(img_bgr)
            if gcv.get("status") == "ok" and gcv.get("text"):
                gcv_post = extract_structured_fields(gcv["text"], canonical_category, source_engine="GoogleCloudVision")
                gcv_map = {f["label"]: f for f in gcv_post.get("fields", [])}
                merged = []
                recovered = []
                for f in primary_post.get("fields", []):
                    if f.get("extraction_status") != "Extracted":
                        cand = gcv_map.get(f["label"])
                        if cand and cand.get("extraction_status") == "Extracted":
                            merged.append(cand)
                            recovered.append(f["label"])
                            continue
                    merged.append(f)
                missing = [f["label"] for f in merged if f.get("extraction_status") != "Extracted"]
                primary_post = {
                    **primary_post,
                    "fields": merged,
                    "missing_fields": missing,
                    "fallback_recommended": len(missing) > 0,
                    "fallback_executed": True,
                    "fallback_status": "cloud_ocr_recovered" if recovered else "cloud_ocr_no_recovery",
                    "fallback_recovered_fields": recovered,
                }
                if not missing:
                    return primary_post
    except Exception:
        pass

    try:
        import cv2

        # OCR-specific preprocessing: grayscale + CLAHE contrast enhancement on original-res image
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)

        reader = _get_easyocr_reader()
        lines = reader.readtext(enhanced, detail=0, paragraph=False)
        fallback_text = "\n".join(str(x) for x in lines if str(x).strip())
        if not fallback_text.strip():
            primary_post["fallback_executed"] = True
            primary_post["fallback_status"] = "NO_TEXT_RETURNED"
            return primary_post

        fb_post = extract_structured_fields(
            canonical_category=canonical_category,
            raw_text=fallback_text,
            source_engine="EasyOCR (Targeted Fallback)",
        )
        fb_map = {f["label"]: f for f in fb_post["fields"]}

        merged_fields: List[Dict[str, Any]] = []
        recovered_labels: List[str] = []
        for f in primary_post["fields"]:
            if f["extraction_status"] != "Extracted":
                cand = fb_map.get(f["label"])
                if cand and cand["extraction_status"] == "Extracted":
                    merged_fields.append(cand)
                    recovered_labels.append(f["label"])
                    continue
            merged_fields.append(f)

        missing_after = [f["label"] for f in merged_fields if f["extraction_status"] != "Extracted"]
        return {
            **primary_post,
            "fields": merged_fields,
            "missing_fields": missing_after,
            "fallback_recommended": len(missing_after) > 0,
            "fallback_executed": True,
            "fallback_status": "RECOVERED" if recovered_labels else "NO_NEW_FIELDS",
            "fallback_recovered_fields": recovered_labels,
            "fallback_normalized_text": fb_post["normalized_text"],
        }
    except Exception as exc:
        primary_post["fallback_executed"] = True
        primary_post["fallback_status"] = f"FALLBACK_UNAVAILABLE: {type(exc).__name__}"
        return primary_post

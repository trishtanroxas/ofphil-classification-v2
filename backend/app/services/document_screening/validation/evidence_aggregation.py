"""
Evidence Aggregation Engine for OFPHIL Document Authenticity Verification.

Approved Decision Paradigm:
A document must NEVER be labeled 'Authentic' simply because checks return no suspicious indicators.
Checks provide different kinds of evidence; none independently proves authenticity.

Screening Statuses:
1. NO_SUSPICIOUS_INDICATORS (No anomaly detected among performed checks, but not a legal proof of genuineness)
2. NEEDS_VERIFICATION (Missing metadata, borderline quality, photocopies, or partial checks needing MSW follow-up)
3. FLAGGED_FOR_MANUAL_REVIEW (Forensic anomalies detected: ELA, noise, editing tags, copy-move duplication)
4. INSUFFICIENT_IMAGE_QUALITY (Resolution too low, severe blur, or corrupted payload)

Individual Module Statuses:
- PASSED
- SUSPICIOUS
- NOT_EVALUATED
- INSUFFICIENT_EVIDENCE
"""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ScreeningAssessment(BaseModel):
    status: str  # Internal workflow status: NO_SUSPICIOUS_INDICATORS | NEEDS_VERIFICATION | FLAGGED_FOR_MANUAL_REVIEW | INSUFFICIENT_IMAGE_QUALITY
    assessment_result: str = "INCONCLUSIVE"  # User-facing: AUTHENTIC | COUNTERFEIT | INCONCLUSIVE | NEEDS_VERIFICATION
    assessment_explanation: str = ""
    evidence_table: List[Dict[str, Any]] = Field(default_factory=list)
    passed_checks: List[str] = Field(default_factory=list)
    suspicious_findings: List[str] = Field(default_factory=list)
    unevaluated_checks: List[str] = Field(default_factory=list)
    tamper_risk: str  # LOW | MEDIUM | HIGH | UNDETERMINED
    document_integrity_screening_score: float = Field(
        default=100.0,
        description="Experimental evidence-based screening concern index (0.0% to 100.0%). NOT an authenticity probability."
    )
    score_interpretation: str = Field(
        default="Experimental Screening Concern Index",
        description="Explains what the screening score indicates."
    )
    score_contributors: List[str] = Field(
        default_factory=list,
        description="List of positive or negative evidence contributors to the screening score."
    )
    reason: str
    summary: str
    supporting_evidence: List[str] = Field(default_factory=list)
    confidence_assessment: str
    disclaimer: str = (
        "Automated forensic screening provides evidence of integrity or anomalies. "
        "It does NOT establish government issuing-authority verification or replace certified MSW document validation."
    )


class EvidenceAggregationEngine:
    """
    Consolidates forensic findings, signature detection, stamp presence,
    classification, EdgeDoc, and OCR signals into a defensible evidential assessment.
    """

    def aggregate(
        self,
        forensic_results: Dict[str, Any],
        signature_result: Dict[str, Any],
        stamp_result: Dict[str, Any],
        ocr_result: Dict[str, Any],
        document_type: str = "general",
        classification_result: Optional[Dict[str, Any]] = None,
        edgedoc_result: Optional[Dict[str, Any]] = None,
        logo_result: Optional[Dict[str, Any]] = None,
        validation_result: Optional[Dict[str, Any]] = None,
    ) -> ScreeningAssessment:
        supporting_evidence: List[str] = []
        suspicious_modules: List[str] = []
        quality_warning_modules: List[str] = []
        insufficient_modules: List[str] = []
        not_evaluated_modules: List[str] = []
        passed_modules: List[str] = []

        # Audit forensic checks

        for module_name, check_data in forensic_results.items():
            mod_status = check_data.get("status", "NOT_EVALUATED")
            mod_details = check_data.get("details", "")
            if mod_status == "SUSPICIOUS":
                suspicious_modules.append(module_name)
                supporting_evidence.append(f"[{module_name.upper()}] Suspicious finding: {mod_details}")
            elif mod_status == "QUALITY_WARNING":
                quality_warning_modules.append(module_name)
                supporting_evidence.append(f"[{module_name.upper()}] Image quality / forensic warning: {mod_details}")
            elif mod_status == "INSUFFICIENT_EVIDENCE":
                insufficient_modules.append(module_name)
            elif mod_status == "NOT_EVALUATED":
                not_evaluated_modules.append(module_name)
            elif mod_status == "PASSED":
                passed_modules.append(module_name)
                if "disparity" in mod_details or "Uniform" in mod_details or "meets" in mod_details:
                    supporting_evidence.append(f"[{module_name.upper()}] Consistent: {mod_details}")

        # Audit Signature
        sig_status = signature_result.get("status", "NOT_EVALUATED")
        sig_presence = signature_result.get("presence", False)
        doc_type_upper = document_type.upper()
        sig_not_required = any(k in doc_type_upper for k in ("ELECTRICITY", "WATER", "UTILITY", "BILL"))
        if sig_status == "SUSPICIOUS":
            suspicious_modules.append("signature_screening")
            supporting_evidence.append(f"[SIGNATURE] Suspicious: {signature_result.get('details', '')}")
        elif sig_status == "NOT_EVALUATED":
            if not sig_not_required:
                not_evaluated_modules.append("signature_screening")
        elif sig_status == "INSUFFICIENT_EVIDENCE":
            insufficient_modules.append("signature_screening")
        elif sig_presence:
            passed_modules.append("signature_presence")
            supporting_evidence.append("[SIGNATURE] Presence detected (does not verify signer identity).")
        else:
            if any(k in doc_type_upper for k in ("INDIGENCY", "CERTIFICATE", "SIGNED")):
                supporting_evidence.append("[SIGNATURE] Missing expected handwritten signature in target credential.")

        # Audit Classification (ResNet-50) & Forgery Detection (Stage 4A/4B / EdgeDoc)
        if classification_result:
            cls_load = str(classification_result.get("model_loading_status", "")).upper()
            if cls_load in ("MODEL_NOT_CONFIGURED", "MODEL_NOT_AVAILABLE", "NOT_LOADED"):
                not_evaluated_modules.append("resnet50_classification")
        if edgedoc_result:
            ed_stat = str(edgedoc_result.get("status", "")).upper()
            stage_key = str(edgedoc_result.get("model_stage") or "stage4_forgery_detection").lower()
            if ed_stat == "SUSPICIOUS":
                suspicious_modules.append("stage4_forgery_detection")
                supporting_evidence.append(
                    f"[STAGE4_FORGERY] Suspicious manipulation indicator: {edgedoc_result.get('details', '')}"
                )
            elif ed_stat in ("PASSED", "AUTHENTIC"):
                passed_modules.append("stage4_forgery_detection")
                supporting_evidence.append(
                    f"[STAGE4_FORGERY] Visual screening passed: {edgedoc_result.get('details', '')}"
                )
            elif ed_stat in ("MODEL_NOT_CONFIGURED", "MODEL_NOT_AVAILABLE", "MODEL_LOADING_FAILED", "NOT_EVALUATED"):
                not_evaluated_modules.append(stage_key)

        # Audit Stamp / Seal
        stamp_status = stamp_result.get("status", "NOT_EVALUATED")
        stamp_presence = stamp_result.get("presence", False)
        if stamp_status == "SUSPICIOUS":
            suspicious_modules.append("stamp_seal_screening")
            supporting_evidence.append(f"[STAMP_SEAL] Suspicious: {stamp_result.get('details', '')}")
        elif stamp_status == "NOT_EVALUATED":
            not_evaluated_modules.append("stamp_seal_screening")
        elif stamp_status == "INSUFFICIENT_EVIDENCE":
            insufficient_modules.append("stamp_seal_screening")
        elif stamp_presence:
            passed_modules.append("stamp_seal_presence")
            supporting_evidence.append("[STAMP_SEAL] Stamp/seal geometry detected (does not verify issuing authority legitimacy).")

        # Audit OCR
        ocr_status = ocr_result.get("status", "NOT_EVALUATED")
        ocr_text = ocr_result.get("extracted_text") or ""
        ocr_conf = ocr_result.get("confidence_score")
        if ocr_status == "INSUFFICIENT_EVIDENCE" or (ocr_status == "COMPLETED" and not ocr_text):
            supporting_evidence.append("[OCR] No machine-readable textual fields extracted from document.")
        elif ocr_status == "COMPLETED":
            supporting_evidence.append(f"[OCR] Machine text extracted (confidence: {ocr_conf or 'N/A'}).")

        # Determine Final Aggregated Screening Status & Document Integrity Screening Score
        # Rule 1: Insufficient image quality
        res_check = forensic_results.get("resolution_analysis", {})
        if (
            res_check.get("status") == "INSUFFICIENT_EVIDENCE"
            or len(insufficient_modules) >= 3
        ):
            final_status = "INSUFFICIENT_IMAGE_QUALITY"
            tamper_risk = "UNDETERMINED"
            reason = "Document spatial resolution or image clarity is insufficient to perform reliable evidential forensic analysis."
            summary = "Insufficient image quality for digital forensic verification. Physical inspection recommended."
            confidence = "LOW"
            screening_score = 40.0
            score_interpretation = "Insufficient Image Quality (Inconclusive Forensic Screening)"

        # Rule 2: Elevated or moderate tampering / authenticity anomalies detected
        elif len(suspicious_modules) >= 2 or any(
            m in suspicious_modules for m in ("metadata_analysis", "copy_move_analysis")
        ):
            final_status = "FLAGGED_FOR_MANUAL_REVIEW"
            tamper_risk = "HIGH" if len(suspicious_modules) >= 2 else "MEDIUM"
            reason = f"Corroborated forensic anomalies detected in: {', '.join(suspicious_modules)}."
            summary = f"Elevated anomaly concern ({len(suspicious_modules)} suspicious indicators detected across screening stages)."
            confidence = "HIGH" if len(suspicious_modules) >= 2 else "MODERATE"
            penalty = 30.0 * len(suspicious_modules)
            screening_score = max(15.0, round(100.0 - penalty, 1))
            score_interpretation = "Elevated Anomaly Concern (Authenticity Discrepancies Detected)"

        elif len(suspicious_modules) == 1:
            # Distinguish conflicting evidence (e.g., EfficientNetV2-S PASSED vs single forensic indicator)
            if "stage4_forgery_detection" in passed_modules and "stage4_forgery_detection" not in suspicious_modules:
                final_status = "CONFLICTING_EVIDENCE"
                tamper_risk = "UNDETERMINED"
                reason = f"Conflicting evidence: classifier passed while {suspicious_modules[0]} raised a forensic indicator."
                summary = f"Conflicting evidence between classifier and {suspicious_modules[0]}; review recommended."
                confidence = "MODERATE"
                screening_score = 72.0
                score_interpretation = "Conflicting Evidence (Review Recommended)"
            else:
                final_status = "FLAGGED_FOR_MANUAL_REVIEW"
                tamper_risk = "MEDIUM"
                reason = f"Isolated forensic anomaly detected in {suspicious_modules[0]}."
                summary = f"Isolated anomaly detected ({suspicious_modules[0]}) in automated authenticity analysis."
                confidence = "MODERATE"
                screening_score = 65.0
                score_interpretation = "Potential Manipulation Detected (Isolated Indicator)"

        elif quality_warning_modules:
            final_status = "IMAGE_QUALITY_WARNING"
            tamper_risk = "LOW"
            reason = f"Image quality / acquisition warning in: {', '.join(quality_warning_modules)} (no corroborated manipulation indicators)."
            summary = "Image quality warning detected (blur or acquisition noise variation); no manipulation indicators confirmed."
            confidence = "MODERATE"
            screening_score = 84.0
            score_interpretation = "Image Quality Warning (No Manipulation Indicators Detected)"

        # Rule 3: Needs verification (missing critical evidence, unverified checks, photocopies, missing signature)
        elif (
            len(not_evaluated_modules) >= 2
            or (forensic_results.get("metadata_analysis", {}).get("status") == "NOT_EVALUATED")
            or (any(k in document_type.upper() for k in ("INDIGENCY", "CERTIFICATE")) and not sig_presence)
        ):
            final_status = "NEEDS_VERIFICATION"
            tamper_risk = "UNDETERMINED"
            unverified_notes = []
            if forensic_results.get("metadata_analysis", {}).get("status") == "NOT_EVALUATED":
                unverified_notes.append("missing EXIF metadata")
            if not sig_presence and any(k in document_type.upper() for k in ("INDIGENCY", "CERTIFICATE")):
                unverified_notes.append("unconfirmed ink signature")
            if not_evaluated_modules:
                unverified_notes.append(f"{len(not_evaluated_modules)} unevaluated module(s)")

            reason = f"Document lacks complete digital evidence ({', '.join(unverified_notes)})."
            summary = "Incomplete automated evidence coverage; secondary document verification recommended."
            confidence = "MODERATE"
            screening_score = 82.5
            score_interpretation = "Standard Screening Passed with Secondary Verifications Pending"

        # Rule 4: No suspicious indicators (all evaluated modules passed without anomaly)
        else:
            final_status = "NO_SUSPICIOUS_INDICATORS"
            tamper_risk = "LOW"
            reason = "Automated forensic screening did not detect image tampering, compression disparities, copy-move duplication, or metadata anomalies."
            summary = "No suspicious forensic indicators detected across all executed screening modules."
            confidence = "HIGH"
            screening_score = 96.0
            score_interpretation = "High Integrity Indicator (Zero Forensic Anomalies Detected)"

        # Map to meaningful user-facing Document Assessment Result
        # Never classify as COUNTERFEIT from a single isolated abnormal metric.
        if final_status == "INSUFFICIENT_IMAGE_QUALITY":
            assessment_result = "INCONCLUSIVE"
        elif len(suspicious_modules) >= 3:
            assessment_result = "COUNTERFEIT"
        elif len(suspicious_modules) == 2:
            assessment_result = "NEEDS_VERIFICATION"
        elif len(suspicious_modules) == 1:
            assessment_result = "INCONCLUSIVE"
        elif final_status == "NEEDS_VERIFICATION" or len(not_evaluated_modules) >= 1:
            assessment_result = "NEEDS_VERIFICATION"
        elif len(passed_modules) >= 4 and len(suspicious_modules) == 0 and len(insufficient_modules) == 0:
            assessment_result = "AUTHENTIC"
        else:
            assessment_result = "INCONCLUSIVE"

        # Build structured 10-row Evidence Table from actual backend outputs
        cls = classification_result or {}
        ed = edgedoc_result or {}
        ela = forensic_results.get("ela_analysis", {})
        noise = forensic_results.get("noise_analysis", {})
        orb = forensic_results.get("copy_move_analysis", {})
        edge = forensic_results.get("edge_analysis", {})
        meta = forensic_results.get("metadata_analysis", {})

        evidence_table = [
            {
                "check": "Document Classification (ResNet-50)",
                "result": cls.get("model_loading_status") or cls.get("classification_status") or "NOT_EVALUATED",
                "finding": cls.get("category_name") or cls.get("reason") or "Not evaluated",
                "artifact": None,
            },
            {
                "check": "OCR & Extracted Information (PaddleOCR)",
                "result": ocr_result.get("status", "NOT_EVALUATED"),
                "finding": f"Extracted text ({len(ocr_text)} chars)" if ocr_text else (ocr_result.get("unavailable_reason") or "No text extracted"),
                "artifact": None,
            },
            {
                "check": ed.get("model_name") or "Forgery & Manipulation Detection (Stage 4A/4B)",
                "result": ed.get("status", "NOT_EVALUATED"),
                "finding": ed.get("predicted_label") or ed.get("predicted_classification") or ed.get("details") or "Not evaluated",
                "artifact": ed.get("localization_artifact"),
            },
            {
                "check": "Signature Screening",
                "result": signature_result.get("signature_status", "NOT_EVALUATED"),
                "finding": signature_result.get("details", "Not evaluated"),
                "artifact": (signature_result.get("crop_artifacts") or [None])[0],
            },
            {
                "check": "Stamp & Seal Screening",
                "result": stamp_result.get("stamp_status", "NOT_EVALUATED"),
                "finding": stamp_result.get("details", "Not evaluated"),
                "artifact": (stamp_result.get("crop_artifacts") or [None])[0],
            },
            {
                "check": "Logo Localization",
                "result": (logo_result or {}).get("logo_status", "NOT_EVALUATED"),
                "finding": (logo_result or {}).get("details", "Logo localization not evaluated"),
                "artifact": ((logo_result or {}).get("crop_artifacts") or [None])[0],
            },
            {
                "check": "Information Validation (Stage 5)",
                "result": (validation_result or {}).get("status", "NOT_EVALUATED"),
                "finding": (validation_result or {}).get("details", "Cross-check completed"),
                "artifact": None,
            },
            {
                "check": "Error Level Analysis (ELA)",
                "result": ela.get("status", "NOT_EVALUATED"),
                "finding": ela.get("details", "Not evaluated"),
                "artifact": "ela",
            },
            {
                "check": "Laplacian Noise Analysis",
                "result": noise.get("status", "NOT_EVALUATED"),
                "finding": noise.get("details", "Not evaluated"),
                "artifact": "laplacian",
            },
            {
                "check": "ORB Copy-Move Detection",
                "result": orb.get("status", "NOT_EVALUATED"),
                "finding": orb.get("details", "Not evaluated"),
                "artifact": "orb_copy_move",
            },
            {
                "check": "Edge Gradient Analysis",
                "result": edge.get("status", "NOT_EVALUATED"),
                "finding": edge.get("details", "Not evaluated"),
                "artifact": "edge_gradient",
            },
            {
                "check": "Metadata Analysis",
                "result": meta.get("status", "NOT_EVALUATED"),
                "finding": meta.get("details", "Not evaluated"),
                "artifact": None,
            },
        ]

        # Concise evidence-grounded explanation
        exp_parts = [f"Document assessment: {assessment_result}."]
        if cls.get("category_name"):
            exp_parts.append(f"Classified as {cls['category_name']}.")
        elif cls.get("model_loading_status") == "MODEL_NOT_CONFIGURED":
            exp_parts.append("ResNet-50 classification weights are not configured.")
        if ocr_text:
            exp_parts.append("OCR extracted readable text from the document.")
        if signature_result.get("presence"):
            exp_parts.append(f"{signature_result.get('signatures_detected_count', 0)} signature region(s) detected (reference matching: {signature_result.get('reference_matching', {}).get('status', 'NOT_EVALUATED')}).")
        if stamp_result.get("presence"):
            exp_parts.append(f"{stamp_result.get('stamps_detected_count', 0)} stamp/seal region(s) detected (reference matching: {stamp_result.get('reference_matching', {}).get('status', 'NOT_EVALUATED')}).")
        if suspicious_modules:
            exp_parts.append(f"Suspicious indicators were observed in {', '.join(suspicious_modules)}.")
            if len(suspicious_modules) == 1:
                exp_parts.append("An isolated forensic indicator alone is insufficient to establish document counterfeiting.")
        elif assessment_result == "AUTHENTIC":
            exp_parts.append("All evaluated checks passed without suspicious indicators (does not constitute issuing-authority verification).")
        assessment_explanation = " ".join(exp_parts)

        return ScreeningAssessment(
            status=final_status,
            assessment_result=assessment_result,
            assessment_explanation=assessment_explanation,
            evidence_table=evidence_table,
            passed_checks=passed_modules,
            suspicious_findings=suspicious_modules,
            unevaluated_checks=not_evaluated_modules + insufficient_modules,
            tamper_risk=tamper_risk,
            document_integrity_screening_score=screening_score,
            score_interpretation=score_interpretation,
            score_contributors=passed_modules + ([f"anomalies_flagged: {len(suspicious_modules)}"] if suspicious_modules else []),
            reason=reason,
            summary=summary,
            supporting_evidence=supporting_evidence,
            confidence_assessment=confidence,
        )


evidence_aggregation_engine = EvidenceAggregationEngine()

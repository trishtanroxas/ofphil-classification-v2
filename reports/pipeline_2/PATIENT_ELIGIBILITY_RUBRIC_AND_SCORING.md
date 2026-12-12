# OFPHIL Patient Eligibility — Financial & DOH-PIE MSW Rubric and Scoring Specification

**Date:** 2026-12-12  
**Verified Source Code:** `backend/app/services/classification_service.py` (lines 30–360)

---

## 1. Financial Classification Rubric (Decimal-Safe PHP Arithmetic)

- **Formula:**
  $$\text{Monthly Per Capita Income} = \text{round}\left(\frac{\text{Total Monthly Household Income}}{\text{Household Size}}, 2\right)$$
- **Reference Constants:**
  - Monthly Per Capita Poverty Threshold (`PCPT_REFERENCE`): **`₱3,368.40`**
  - Family-of-Five Reference (`FAMILY_OF_FIVE_REFERENCE`): **`₱16,842.00`** (`5 × ₱3,368.40`)
- **Verified Poverty Threshold Multipliers:**

| Classification Tier | Multiplier on PCPT (`₱3,368.40`) | Exact Monthly Per Capita Bracket (PHP) |
|---|---|---|
| **`INDIGENT`** | `≤ 1.4×` | `≤ ₱4,715.76` |
| **`FINANCIALLY_INCAPACITATED_B1`** | `> 1.4×` to `≤ 1.8×` | `₱4,715.77 – ₱6,063.12` |
| **`FINANCIALLY_INCAPACITATED_B2`** | `> 1.8×` to `≤ 2.2×` | `₱6,063.13 – ₱7,410.48` |
| **`FINANCIALLY_CAPACITATED`** | `> 2.2×` | `> ₱7,410.48` |

---

## 2. DOH-PIE MSW Psychosocial Scoring & Decision Logic

- **Severity Average (`1.00 – 6.00`):** Arithmetic mean of 5 PIE domains (`health_severity_avg`, `discrimination_severity`, `safety_severity`, `roles_severity`, `environment_severity`).
- **Coping Average (`1.00 – 6.00`):** Arithmetic mean of 4 PIE domains (`health_coping_avg`, `discrimination_coping`, `safety_coping`, `roles_coping`).
- **Composite Psychosocial Risk Score Formula (Range `13.5 – 81.0`, NOT `0–100%`):**
  $$\text{Composite Risk Score} = (\text{Average Severity} \times 8.5) + (\text{Average Coping} \times 5.0)$$
  - Because both inputs span `[1.0, 6.0]`, the theoretical range is **`[13.5, 81.0]`**. It must be documented as a **composite score**, not a percentage (`%`), while keeping the formula unchanged pending institutional MSW validation.
- **Mathematical Redundancy Audit of the Precedence-Ordered `OR` Conditions:**
  1. **`INDIGENT` (`avg_sev ≥ 3.8` OR `avg_cop ≥ 3.8` OR `risk ≥ 65.0` OR initial-load `income ≤ ₱14,000`):** If `avg_sev < 3.8` AND `avg_cop < 3.8`, max `risk = 3.79 × 13.5 = 51.17 < 65.0`. Therefore, **`risk ≥ 65.0` is mathematically redundant** and can never trigger independently.
  2. **`FINANCIALLY_INCAPACITATED_B1` (`avg_sev ≥ 2.8` OR `avg_cop ≥ 2.8` OR `risk ≥ 45.0`):** If `avg_sev < 2.8` AND `avg_cop < 2.8`, max `risk = 2.79 × 13.5 = 37.67 < 45.0`. Therefore, **`risk ≥ 45.0` is mathematically redundant** and can never trigger independently.
  3. **`FINANCIALLY_INCAPACITATED_B2` (`risk ≥ 30.0` OR initial-load `income ≤ ₱25,000`):** **Mathematically active** — `avg_sev, avg_cop ∈ [2.23, 2.79]` produces `risk ∈ [30.0, 37.67]`, triggering `B2` cleanly.
  4. **`FINANCIALLY_CAPACITATED`:** Otherwise.
- **Incomplete Input Guardrail:** Missing required PIE factors raise HTTP `422` (`Incomplete assessment factors`) rather than defaulting to `0` or denying eligibility.

---

## 3. Attribution: Official Standards vs. OFPHIL-Specific / Researcher-Supplied Constants
- **Official National/Clinical Frameworks:** PSA poverty-threshold methodology and DOH-MSSAT / PIE 6-level framework establish the conceptual basis only.
- **OFPHIL-Configured / Researcher-Supplied Constants (NOT Verified in Any Repo PSA/DOH Publication):** `₱3,368.40` PCPT (`₱16,842.00` Family of 5), `1.4× / 1.8× / 2.2×` multipliers, `8.5 / 5.0` risk weights, and `₱14,000 / ₱25,000` initial-load income thresholds. Do **not** attribute these specific numbers directly to PSA or DOH without a verified publication citation or signed MSW confirmation.

# Official Assessment Rubric (Verified System Implementation)

Source: `backend/app/services/classification_service.py` (L30–L90).

## 1. OFPHIL Financial Classification Brackets (Monthly Per Capita Income)
| Classification | Monthly Per Capita Income (PHP) | Precedence |
|---|---|---|
| `INDIGENT` | ≤ `4,715.76` (≤ 1.4× PSA PCPT `3,368.40`) | 1 (Highest) |
| `FINANCIALLY_INCAPACITATED_B1` | `4,715.77` – `6,063.12` | 2 |
| `FINANCIALLY_INCAPACITATED_B2` | `6,063.13` – `7,410.48` | 3 |
| `FINANCIALLY_CAPACITATED` | > `7,410.48` | 4 |

## 2. DOH-PIE Qualitative-to-Numerical Scales (1.0–6.0) & MSW Thresholds
- **Severity Index:** `1.0` Minimal, `2.0` Mild, `3.0` Moderate, `4.0` Moderately Severe, `5.0` Severe, `6.0` Catastrophic.
- **Coping Index:** `1.0` Superior, `2.0` Adequate, `3.0` Vulnerable, `4.0` Inadequate, `5.0` Severe Breakdown, `6.0` Crisis.
- **MSW Thresholds:** `INDIGENT` (Severity ≥ `3.8`, Coping ≥ `3.8`, Risk ≥ `65.0`, Income ≤ `PHP 14,000`); `B1` (Severity ≥ `2.8`, Coping ≥ `2.8`, Risk ≥ `45.0`); `B2` (Risk ≥ `30.0`, Income ≤ `PHP 25,000`).

> **Validation Status:** Implemented from user-supplied OFPHIL reference rubrics (`Verified system implementation`); formal signed institutional policy PDF and Statistician Consultation Certificate are **Pending institutional confirmation**.

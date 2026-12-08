# ResNet-50 Dataset Bias & Shortcut Learning Analysis (Train + Val)

## 1. File Format Distribution (Shortcut Risk)
- `.png` appears **exclusively** in `government_id` (`240` images) and `electricity_bill` (`30` images), and **`0`** in `certificate_of_indigency`, `medical_certificate`, and `water_bill`.

## 2. Authentic vs. Synthetic Domain Imbalance
| Class | Authentic | Fake / Synthetic | Synthetic Share |
|---|---:|---:|---:|
| `government_id` | 68 | 246 | **78.3%** |
| `water_bill` | 20 | 88 | **81.5%** |
| `electricity_bill` | 32 | 82 | **71.9%** |
| `certificate_of_indigency` | 54 | 81 | **60.0%** |
| `medical_certificate` | 22 | **0** | **0.0%** |

## 3. Generalization Risk
Yes — validation accuracy (`99.19%`) is **potentially inflated** by: (1) synthetic template repetition across splits (219 `dHash <= 6` pairs), (2) strong domain/format correlation (PNG digital renders vs. JPEG camera/photocopy captures), and (3) tiny `medical_certificate` validation support (`n=4`).

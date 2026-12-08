# Historical PaddleOCR Metrics Verification
**Status**: **VERIFIED** (Directly from locked evaluation JSON artifacts; distinct from recognition confidence scores)

## Printed PP-OCRv5 (`paddleocr_printed_v4_metrics.json`, `n = 1,481` untouched test)
```json
{
  "n": 1481,
  "cer": 0.2799,
  "wer": 0.443,
  "char_accuracy": 0.7201,
  "norm_cer": 0.2605,
  "norm_wer": 0.3855,
  "norm_char_accuracy": 0.7395,
  "exact_match_acc": 0.6347,
  "norm_exact_match_acc": 0.7036,
  "loss": 0.9547,
  "avg_latency_ms": 43.6
}
```

## Handwritten PP-OCRv5 (`paddleocr_handwritten_v1_metrics.json`)
- **Pretrained Baseline**:
```json
{
  "n": 83,
  "cer": 0.4863,
  "wer": 0.8158,
  "char_accuracy": 0.5137,
  "norm_cer": 0.4655,
  "norm_wer": 0.7831,
  "norm_char_accuracy": 0.5345,
  "exact_match_acc": 0.3012,
  "norm_exact_match_acc": 0.3614,
  "loss": 64.1306,
  "avg_latency_ms": 12.98
}
```
- **Finetuned `hw_v1`**:
```json
{
  "n": 83,
  "cer": 0.4661,
  "wer": 0.8211,
  "char_accuracy": 0.5339,
  "norm_cer": 0.4381,
  "norm_wer": 0.7619,
  "norm_char_accuracy": 0.5619,
  "exact_match_acc": 0.2892,
  "norm_exact_match_acc": 0.3494,
  "loss": 64.1497,
  "avg_latency_ms": 126.21
}
```

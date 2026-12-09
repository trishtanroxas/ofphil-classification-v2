"""
OFPHIL — Prepare Local Unified PaddleOCR (en_PP-OCRv5 Mobile) Config, Pretrained Weights & GPU Smoke Test
- Reuses existing corrected unified dataset (data/processed/pipeline_1_paddleocr_unified_v1/)
- Downloads official en_PP-OCRv5_mobile_rec_pretrained.pdparams
- Writes configs/paddleocr/ofphil_en_ppocrv5_unified_local.yml with exact official PPLCNetV3 + MultiHead(SVTR+CTCHead+NRTRHead)
- Runs real GPU smoke test on RTX 3050 (4 GB VRAM) for batch sizes 1, 2, and 4 at H=48, W=960
"""
import csv
import pathlib
import random
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
UNI = ROOT / "data/processed/pipeline_1_paddleocr_unified_v1"
PRE_DIR = ROOT / "models/pipeline_1/stage_02_ocr/pretrained"
CFG_DIR = ROOT / "configs/paddleocr"
OUT_MODEL_DIR = ROOT / "models/pipeline_1/stage_02_ocr/en_ppocrv5_unified_local"
PRE_DIR.mkdir(parents=True, exist_ok=True)
CFG_DIR.mkdir(parents=True, exist_ok=True)
OUT_MODEL_DIR.mkdir(parents=True, exist_ok=True)


def main():
    # 1. Build 80:20 balanced train list + printed/handwritten val/test lists
    rows = list(csv.DictReader((UNI / "unified_manifest.csv").open(encoding="utf-8")))
    elig = [r for r in rows if r["ctc_eligible_w960_s8"] == "True"]
    p_tr = [f"{r['image_path']}\t{r['transcription']}" for r in elig if r["split"] == "train" and r["text_type"] == "printed"]
    h_tr = [f"{r['image_path']}\t{r['transcription']}" for r in elig if r["split"] == "train" and r["text_type"] == "handwritten"]
    target_h = round(len(p_tr) * 0.25)  # 80:20
    rng = random.Random(42)
    h_bal = [h_tr[i % len(h_tr)] for i in range(target_h)]
    bal = p_tr + h_bal
    rng.shuffle(bal)
    (UNI / "train_list_balanced_80_20.txt").write_text("\n".join(bal) + "\n", encoding="utf-8")

    for sp in ("val", "test"):
        for tt in ("printed", "handwritten"):
            lines = [f"{r['image_path']}\t{r['transcription']}" for r in elig if r["split"] == sp and r["text_type"] == tt]
            (UNI / f"{sp}_{tt}_list.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"LOCAL_LISTS_BUILT: train_80_20={len(bal)} (P={len(p_tr)}, H={len(h_bal)})", flush=True)

    # 2. Download official en_PP-OCRv5_mobile_rec_pretrained.pdparams
    pre_path = PRE_DIR / "en_PP-OCRv5_mobile_rec_pretrained.pdparams"
    if not pre_path.exists():
        url = "https://paddle-model-ecology.bj.bcebos.com/paddlex/official_pretrained_model/en_PP-OCRv5_mobile_rec_pretrained.pdparams"
        print("Downloading official pretrained:", url, flush=True)
        urllib.request.urlretrieve(url, pre_path)
    print(f"PRETRAINED_READY: {pre_path} ({round(pre_path.stat().st_size / (1024 * 1024), 2)} MB)", flush=True)

    # 3. Write official corrected YAML (PPLCNetV3 + MultiHead[SVTR+CTCHead + NRTRHead] + MultiLoss)
    cfg_path = CFG_DIR / "ofphil_en_ppocrv5_unified_local.yml"
    root_posix = ROOT.resolve().as_posix()
    yaml_content = f"""Global:
  model_name: en_PP-OCRv5_mobile_rec
  debug: false
  use_gpu: true
  epoch_num: 50
  use_amp: true
  amp_level: O1
  scale_loss: 1024.0
  use_dynamic_loss_scaling: true
  log_smooth_window: 20
  print_batch_step: 50
  save_model_dir: {root_posix}/models/pipeline_1/stage_02_ocr/en_ppocrv5_unified_local
  save_epoch_step: 1
  eval_batch_step: [0, 1000]
  cal_metric_during_train: true
  pretrained_model: {root_posix}/models/pipeline_1/stage_02_ocr/pretrained/en_PP-OCRv5_mobile_rec_pretrained
  checkpoints:
  save_inference_dir: {root_posix}/models/pipeline_1/stage_02_ocr/en_ppocrv5_unified_local/inference_model
  use_visualdl: false
  infer_img:
  character_dict_path: {root_posix}/data/processed/pipeline_1_paddleocr_unified_v1/unified_dict.txt
  max_text_length: &max_text_length 120
  infer_mode: false
  use_space_char: true
  distributed: false
  save_res_path: {root_posix}/reports/pipeline_1/paddleocr_unified_v1/predicts_local.txt
  d2s_train_image_shape: [3, 48, 960]

Optimizer:
  name: Adam
  beta1: 0.9
  beta2: 0.999
  lr:
    name: Cosine
    learning_rate: 0.0005
    warmup_epoch: 2
  regularizer:
    name: L2
    factor: 3.0e-05

Architecture:
  model_type: rec
  algorithm: SVTR_LCNet
  Transform:
  Backbone:
    name: PPLCNetV3
    scale: 0.95
  Head:
    name: MultiHead
    head_list:
      - CTCHead:
          Neck:
            name: svtr
            dims: 120
            depth: 2
            hidden_dims: 120
            kernel_size: [1, 3]
            use_guide: True
          Head:
            fc_decay: 0.00001
      - NRTRHead:
          nrtr_dim: 384
          max_text_length: *max_text_length

Loss:
  name: MultiLoss
  loss_config_list:
    - CTCLoss:
    - NRTRLoss:

PostProcess:
  name: CTCLabelDecode

Metric:
  name: RecMetric
  main_indicator: acc
  ignore_space: False

Train:
  dataset:
    name: SimpleDataSet
    data_dir: {root_posix}/
    label_file_list:
      - {root_posix}/data/processed/pipeline_1_paddleocr_unified_v1/train_list_balanced_80_20.txt
    transforms:
      - DecodeImage:
          img_mode: BGR
          channel_first: false
      - RecAug:
      - MultiLabelEncode:
          gtc_encode: NRTRLabelEncode
      - RecResizeImg:
          image_shape: [3, 48, 960]
      - KeepKeys:
          keep_keys: ['image', 'label_ctc', 'label_gtc', 'length', 'valid_ratio']
  loader:
    shuffle: true
    batch_size_per_card: 2
    drop_last: true
    num_workers: 0

Eval:
  dataset:
    name: SimpleDataSet
    data_dir: {root_posix}/
    label_file_list:
      - {root_posix}/data/processed/pipeline_1_paddleocr_unified_v1/val_list.txt
    transforms:
      - DecodeImage:
          img_mode: BGR
          channel_first: false
      - MultiLabelEncode:
          gtc_encode: NRTRLabelEncode
      - RecResizeImg:
          image_shape: [3, 48, 960]
      - KeepKeys:
          keep_keys: ['image', 'label_ctc', 'label_gtc', 'length', 'valid_ratio']
  loader:
    shuffle: false
    drop_last: false
    batch_size_per_card: 2
    num_workers: 0
"""
    cfg_path.write_text(yaml_content, encoding="utf-8")
    print("YAML_WRITTEN:", cfg_path, flush=True)

    # 4. Run actual PaddleOCR model + pretrained weight loading + GPU benchmark (batch=1, 2, 4)
    sys.path.insert(0, str(ROOT / "tools/PaddleOCR"))
    import paddle
    from ppocr.modeling.architectures import build_model
    from ppocr.losses import build_loss
    from ppocr.utils.save_load import load_pretrained_params
    from tools.program import load_config

    cfg = load_config(str(cfg_path))
    # Set out_channels from unified_dict (100 chars + blank = 101 for CTC, +3 for NRTR)
    cfg["Architecture"]["Head"]["out_channels_list"] = {"CTCLabelDecode": 101, "SARLabelDecode": 103, "NRTRLabelDecode": 104}
    model = build_model(cfg["Architecture"])
    load_pretrained_params(model, str(PRE_DIR / "en_PP-OCRv5_mobile_rec_pretrained"))
    loss_fn = build_loss(cfg["Loss"])
    opt = paddle.optimizer.Adam(learning_rate=0.0005, parameters=model.parameters())

    model.train()
    for bs in (1, 2, 4):
        try:
            paddle.device.cuda.empty_cache()
            t0 = time.time()
            x = paddle.randn([bs, 3, 48, 960], dtype="float32")
            lbl_ctc = paddle.randint(1, 101, shape=[bs, 120], dtype="int64")
            lbl_gtc = paddle.randint(1, 101, shape=[bs, 120], dtype="int64")
            lens = paddle.full([bs], 20, dtype="int64")
            batch = [x, lbl_ctc, lbl_gtc, lens]
            preds = model(x, data=batch[1:])
            losses = loss_fn(preds, batch)
            loss = losses["loss"]
            assert paddle.isfinite(loss).item(), f"Non-finite loss at batch={bs}"
            loss.backward()
            opt.step()
            opt.clear_grad()
            dt = (time.time() - t0) * 1000.0
            vram = paddle.device.cuda.max_memory_allocated() / (1024 * 1024)
            ctc_shape = list(preds["ctc"].shape) if isinstance(preds, dict) and "ctc" in preds else "ok"
            print(f"GPU_SMOKE_PASS batch={bs} | ctc_out={ctc_shape} | loss={float(loss):.4f} | {dt:.1f}ms | peak_vram={vram:.1f} MB", flush=True)
        except Exception as e:
            print(f"GPU_SMOKE_FAIL batch={bs}: {type(e).__name__}: {e}", flush=True)


if __name__ == "__main__":
    main()

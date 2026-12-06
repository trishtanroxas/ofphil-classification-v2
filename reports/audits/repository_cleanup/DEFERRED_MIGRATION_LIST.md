# Deferred Migration List

The following items were **not physically moved** during the repository reorganization to avoid interrupting active processes or breaking runtime/production dependencies:

1. **Active YOLOv8s-seg Experiment (`yolov8s-seg.pt`, `data/processed/pipeline1_final_v2/stage3_yolov8s_seg/`)**
   - **Reason:** Active Python process (`smoke_yolov8s_seg`) detected reading `yolov8s-seg.pt` and `yolov8s_seg.yaml` during the pre-reorganization audit.
   - **Action:** Keep weights and dataset manifests in place until YOLOv8s-seg training/evaluation completes.

2. **Running Backend Server (`backend/`, `models/registry/active_model_registry.json`, `models/pipeline_1/`, `models/pipeline_2/`)**
   - **Reason:** Active `uvicorn app.main:app --app-dir backend` server detected. `models/` is already aligned with `pipeline_1/` and `pipeline_2/`.
   - **Action:** Do not physically relocate production/registered model checkpoints.

3. **Experimental Checkpoints (`experiments/checkpoints/pipeline_1/`, `experiments/checkpoints/pipeline_2/`)**
   - **Reason:** Referenced by ongoing PaddleOCR handwritten and SBERT scripts.
   - **Action:** Keep in place; inventory documented in `ACTIVE_AND_ARCHIVED_MODEL_INVENTORY.csv`.

4. **Standalone `experiments/stage3_yolo11n/`**
   - **Reason:** Contains historical YOLO11n run artifacts referenced by evaluation notebooks.
   - **Action:** Preserve in place; canonical scripts are now in `experiments/scripts/pipeline_1_document_processing/stage_03_element_localization/yolo11/`.

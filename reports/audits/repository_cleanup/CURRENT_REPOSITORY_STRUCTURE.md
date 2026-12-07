# OFPHIL Current Canonical Repository Structure

```text
ofphil-classification-v2/
  backend/          # FastAPI production serving & annotator API
  frontend/         # Next.js web application & V3 Mask Editor
  data/             # raw/, interim/ (annotations & element_masks), processed/
  models/           # pipeline_1/, pipeline_2/, archive/, registry/
  experiments/
    scripts/
      pipeline_1_document_processing/       # stage_01..stage_05
      pipeline_2_interview_and_eligibility/ # stage_01..stage_05
    notebooks/                              # pipeline_1, pipeline_2, chapter4, defense_final
    configs/ & checkpoints/
    archive/                                # All superseded scripts, notebooks, configs
  reports/
    pipeline_1/ & pipeline_2/               # Active stage evaluation reports
    chapter4/ & defense/ & audits/ & system_validation/
    archive/                                # Historical experiments & phase reports
  runs/             # YOLO training run logs
```

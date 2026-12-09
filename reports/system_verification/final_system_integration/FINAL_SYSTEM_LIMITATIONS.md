# Final System Limitations
1. Ink seals (`seal`) and dry seals (`dry_seal`) remain unsupported for Stage 4C binary classification.
2. Stage 4C RF remains experimental and advisory only.
3. PaddleOCR runs via subprocess bridge (`venv_paddle`) with cold-start overhead (~1s); persistent worker recommended for production scaling.

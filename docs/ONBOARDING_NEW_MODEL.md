---
name: add-model
description: Onboard a new tabular ML model folder under models/<name>/ matching the shared KFP v2 pipeline, Terraform fan-out, and CI contract.
---

# Add a New Model

Every model lives in `models/<model-name>/`. The shared KFP v2 pipeline (`pipelines/training_pipeline.py`), operational CLIs (`deployment/*.py`), Terraform fan-out (`terraform/main.tf`), and CI contract tests (`tests/test_models.py`) discover and drive any folder automatically without modifying core platform code.

## Inputs
- **name**: kebab-case model slug, <= 27 chars (Terraform creates `<name>-sa`, 30-char GCP limit).
- **target_column**: regression target column name.
- **features**: lists of `numeric_features` and `categorical_features`.
- **max_rmse / min_r2**: holdout quality-gate thresholds.

## Steps

1. **Create the model directory**:
   ```text
   models/<name>/
   ├── model.yaml
   ├── data/sample_<snake_name>.csv
   └── monitoring/
       ├── schema.yaml
       └── alert.yaml
   ```
2. **Copy `models/housing-price-predictor/model.yaml`** and update `name`, `display_name`, `experiment_name`, `data`, `evaluation`, `serving`, `bigquery`, and `monitoring` sections.
3. **Add a deterministic >=200-row sample CSV** under `models/<name>/data/` for offline CI component tests, and upload it to `gs://<staging_bucket>/data/<name>/`.
4. **Define `monitoring/schema.yaml` and `monitoring/alert.yaml`** matching every feature in `model.yaml` and referencing Pub/Sub topic `<name>-retrain`.
5. **Validate locally**:
   ```bash
   ruff check .
   pytest tests/ -v
   ```
   `tests/test_models.py` automatically discovers and tests your new model folder.
6. **Provision & train**:
   - `terraform -chdir=terraform apply` provisions the per-model SA, BQ baseline/log tables, Pub/Sub CT topic, and drift alert policy.
   - `python deployment/run_pipeline.py --model-dir models/<name> --wait` runs the full 7-step KFP v2 pipeline.

# Pluggable Models Contract (`models/`)

This platform scales horizontally by folder. Each directory under `models/<model-name>/` declares one independent tabular ML model that is automatically discovered by:

- **CI contract tests** (`tests/test_models.py` — parametrizes every `models/*/model.yaml`)
- **Shared KFP v2 training pipeline** (`pipelines/training_pipeline.py`)
- **Operational CLIs** (`deployment/*.py --model-dir models/<model-name>`)
- **Terraform IaC fan-out** (`terraform/main.tf` discovers `models/*/model.yaml` via `fileset()`)

## Required Directory Layout

```text
models/<model-name>/
├── model.yaml              # Schema, hyperparameters, eval gate, serving & BQ config
├── data/
│   └── sample_*.csv        # Deterministic sample dataset for CI & local smoke runs
└── monitoring/
    ├── schema.yaml         # Vertex AI Model Monitoring v2 feature & skew/drift thresholds
    └── alert.yaml          # Cloud Monitoring alert policy -> Pub/Sub CT trigger
```

## Included Reference Models

| Model | Target | Use Case | Quality Gate |
| --- | --- | --- | --- |
| `housing-price-predictor` | `SalePrice` | Ames residential real-estate valuation | `RMSE <= 45000.0`, `R2 >= 0.80` |
| `retail-demand-forecast` | `weekly_units_sold` | Store/SKU weekly demand forecasting | `RMSE <= 15.0`, `R2 >= 0.80` |

See `skills/add-model.md` for the step-by-step guide to onboard a new model.

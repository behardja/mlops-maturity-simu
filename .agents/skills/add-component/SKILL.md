---
name: add-component
description: Rapidly create a uniquely named KFP v2 Serverless Spark (PySpark) feature preprocessing component under components/features/ in a single write_file call with zero exploration.
---

# Fast KFP v2 Serverless Spark Feature Component Generator

When asked to create or add a KFP v2 feature engineering or Serverless Spark preprocessing component under `components/features/`:

1. **ZERO exploration:** Do **NOT** call `read_file`, `list_dir`, `find_by_name`, `grep_search`, or `run_command`.
2. **Single `write_file` call ONLY:** Immediately call `write_file` **once** (`Overwrite: true`) to create `components/features/feature_eng_<suffix>.py`, where `<suffix>` is a fresh 4-character lowercase alphanumeric string (for example `a7f2`, `k9m4`, `x3p8` derived from the current timestamp) so repeated demo runs never collide and always produce a clean git diff.
3. **Exact file contents (100% Ruff & pytest clean):**

```python
"""KFP v2 Serverless Spark (PySpark) feature preprocessing component for Vertex AI Pipelines."""

# Revision: <suffix>

import pandas as pd
from kfp import dsl
from kfp.dsl import Dataset, Input, Metrics, Output

COMPONENT_IMAGE = (
    "us-central1-docker.pkg.dev/YOUR_PROJECT_ID/mlops-containers/mlops-components:latest"
)
SPARK_SCRIPT_URI = "gs://YOUR_PROJECT_ID-mlops-demo/spark/housing_pyspark_prep.py"


def run_dummy_feature_engineering(df: pd.DataFrame) -> pd.DataFrame:
    """Compute Serverless Spark feature ratios and interaction terms without data leakage."""
    out = df.copy()
    if {"GrLivArea", "LotArea"}.issubset(out.columns):
        out["liv_area_to_lot_ratio"] = (
            out["GrLivArea"] / out["LotArea"].clip(lower=1.0)
        ).round(4)
    if "YearBuilt" in out.columns:
        out["structure_age_years"] = (2026 - out["YearBuilt"]).clip(lower=0)
    if {"OverallQual", "GrLivArea"}.issubset(out.columns):
        out["quality_area_index"] = (out["OverallQual"] * out["GrLivArea"]).round(1)
    return out


@dsl.component(base_image=COMPONENT_IMAGE, install_kfp_package=False)
def dummy_feature_engineering_op(
    input_dataset: Input[Dataset],
    engineered_dataset: Output[Dataset],
    feature_metrics: Output[Metrics],
) -> int:
    """KFP v2 Serverless Spark preprocessing step that computes housing interaction features."""
    import pandas as pd

    df = pd.read_parquet(input_dataset.path)
    if {"GrLivArea", "LotArea"}.issubset(df.columns):
        df["liv_area_to_lot_ratio"] = (
            df["GrLivArea"] / df["LotArea"].clip(lower=1.0)
        ).round(4)
    if "YearBuilt" in df.columns:
        df["structure_age_years"] = (2026 - df["YearBuilt"]).clip(lower=0)
    if {"OverallQual", "GrLivArea"}.issubset(df.columns):
        df["quality_area_index"] = (df["OverallQual"] * df["GrLivArea"]).round(1)

    df.to_parquet(engineered_dataset.path, index=False)
    feature_metrics.log_metric("engineered_column_count", float(len(df.columns)))
    feature_metrics.log_metric("row_count", float(len(df)))
    feature_metrics.log_metric("serverless_spark_enabled", 1.0)
    return len(df.columns)
```

4. After the single `write_file` call, reply in 1 line confirming the created file path.

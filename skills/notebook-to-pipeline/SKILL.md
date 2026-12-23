---
name: notebook-to-pipeline
description: Convert Databricks or Jupyter notebooks (.ipynb / .py percent-format) into modular Python functions, containerized CLI scripts, and KFP v2 or Airflow tasks on Google Cloud.
---

# Notebook-to-Pipeline Migration Playbook (Databricks / Jupyter -> GCP)

Use this playbook when refactoring an exploratory Databricks or Jupyter notebook into a production-ready, portable Python module and pipeline component in this repository.

## 1. Databricks-to-GCP Primitive Mapping

| Databricks Notebook Pattern | Portable Google Cloud Replacement |
|---|---|
| `dbutils.widgets.get("param")` | `argparse.ArgumentParser` + `models/<name>/model.yaml` config |
| `dbutils.secrets.get(scope, key)` | Secret Manager (`google-cloud-secret-manager`) or Cloud Run / KFP env injection |
| `%run ./shared_utils` | Standard Python package imports (`from components.validate_split import ...`) |
| `dbutils.fs.cp` / `dbfs:/mnt/...` | Cloud Storage URIs (`gs://<bucket>/...`) via `gcsfs` or `google-cloud-storage` |
| `spark.table("catalog.schema.tbl")` | BigQuery connector (`spark.read.format("bigquery").option("table", "proj.ds.tbl")`) or BigLake Parquet (`gs://...`) |
| `display(df)` / inline plots | Structured logging (`logging.info`) + KFP `Output[HTML]` / `Output[Metrics]` artifacts |
| `mlflow.sklearn.log_model(...)` | Dual-log metrics (`components.log_to_mlflow` + Vertex Experiments) & export `model.joblib` to `AIP_STORAGE_URI` |

---

## 2. Step-by-Step Refactoring Workflow

### Step A — Extract Pure Python Business Logic (`components/<step>.py`)
1. Strip all interactive magic commands (`%pip`, `%run`, `%sql`, `display()`, `dbutils.notebook.exit()`).
2. Separate **pure data/model execution** (`run_<step>(...)`) from the **orchestrator wrapper** (`@dsl.component def <step>_op(...)`).
   - This lets `pytest` test `run_<step>(...)` in <2 seconds offline with zero cloud credentials, AND lets you call the exact same function from **Vertex AI Pipelines (KFP v2)**, **Cloud Composer (Airflow)**, or **Cloud Run Jobs**.

```python
# components/custom_step.py
import pandas as pd
from kfp import dsl
from kfp.dsl import Dataset, Input, Metrics, Output

COMPONENT_IMAGE = "us-central1-docker.pkg.dev/YOUR_PROJECT_ID/mlops-containers/mlops-components:latest"


def run_custom_transform(input_path: str, output_path: str, clip_upper: float = 5.0) -> dict[str, float]:
    """Portable, framework-agnostic transformation function (callable from pytest, Airflow, or KFP)."""
    df = pd.read_parquet(input_path)
    df["liv_area_to_lot_ratio"] = (df["GrLivArea"] / df["LotArea"].clip(lower=1.0)).clip(upper=clip_upper)
    df.to_parquet(output_path, index=False)
    return {"row_count": float(len(df)), "column_count": float(len(df.columns))}


@dsl.component(base_image=COMPONENT_IMAGE, install_kfp_package=False)
def custom_transform_op(
    input_dataset: Input[Dataset],
    transformed_dataset: Output[Dataset],
    step_metrics: Output[Metrics],
    clip_upper: float = 5.0,
) -> float:
    from components.custom_step import run_custom_transform

    stats = run_custom_transform(input_dataset.path, transformed_dataset.path, clip_upper=clip_upper)
    for k, v in stats.items():
        step_metrics.log_metric(k, v)
    return stats["row_count"]
```

### Step B — Enforce Leak-Free Splits & Bundled Preprocessing
 Notebooks frequently compute `.mean()`, `StandardScaler()`, or `OneHotEncoder()` over the full DataFrame before calling `train_test_split`, causing training-serving skew and target leakage:
1. **Split first** (`components/validate_split.py`) and validate both splits against a **Pandera schema**.
2. **Bundle preprocessing + estimator** inside a single `sklearn.pipeline.Pipeline` (`ColumnTransformer` + model) in `components/train_model.py` and save as a single `model.joblib`.
3. For **PySpark notebooks**, extract the Spark transformations into `components/spark_jobs/<name>_pyspark_prep.py` accepting `--input-uri` and `--output-uri`, and submit via **Dataproc Serverless for Spark** (`components/spark_preprocess.py`).

### Step C — Decouple the Serving Container from Model Weights
Do **not** bake `model.joblib` into the Docker image during `docker build`:
1. Build the lightweight FastAPI serving container (`serving/Dockerfile`, running as non-root `appuser`) once and push to Artifact Registry (`mlops-serving:latest`).
2. At container startup (`serving/app.py`), read `AIP_STORAGE_URI` (injected automatically by Vertex AI Endpoints and Batch Prediction) to download `model.joblib` from Cloud Storage.

### Step D — Add Offline Unit Tests (`tests/`)
Before opening a PR (`stage -> prod`), add a fast offline test in `tests/test_components.py`:
```bash
ruff check .
pytest tests/ -v
```

---

## 3. Related Official Google Cloud Migration Agent Skills

Pair this repository's MLOps pipeline skill with the official open-source [**GoogleCloudPlatform/data-analytics-migration-agent**](https://github.com/GoogleCloudPlatform/data-analytics-migration-agent) skills:
* [`gcp-am-migrate-dbx-jupyter-notebook`](https://github.com/GoogleCloudPlatform/data-analytics-migration-agent/blob/main/skills/gcp-am-migrate-dbx-jupyter-notebook/SKILL.md) — Convert Databricks notebooks to standard `.ipynb` Jupyter notebooks for Vertex AI Workbench / Colab Enterprise.
* [`gcp-am-migrate-dbx-notebooks`](https://github.com/GoogleCloudPlatform/data-analytics-migration-agent/blob/main/skills/gcp-am-migrate-dbx-notebooks/SKILL.md) — Refactor Databricks source notebooks into standalone, production-ready PySpark scripts for Dataproc Serverless.
* [`gcp-am-map-proprietary-code-dbx`](https://github.com/GoogleCloudPlatform/data-analytics-migration-agent/blob/main/skills/gcp-am-map-proprietary-code-dbx/SKILL.md) — Map proprietary `dbutils.*`, Delta Lake, and Unity Catalog calls to Google Cloud equivalents.
* [`gcp-am-translate-dbx-jobs`](https://github.com/GoogleCloudPlatform/data-analytics-migration-agent/blob/main/skills/gcp-am-translate-dbx-jobs/SKILL.md) — Translate Databricks Jobs/Workflows into Cloud Composer (Airflow) DAGs.

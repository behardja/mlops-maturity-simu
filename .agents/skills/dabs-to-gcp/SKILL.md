---
name: dabs-to-gcp
description: Migrate Databricks Asset Bundles (databricks.yml) and Databricks Workflows into Vertex AI Pipelines (KFP v2), Managed Airflow (Cloud Composer), Dataproc Serverless Spark, and Terraform IaC.
---

# Databricks Asset Bundles (DABs) & Workflows -> GCP Migration Skill

Use this guide when translating a Databricks Asset Bundle (`databricks.yml`) and multi-task Databricks Workflow into Google Cloud MLOps infrastructure and orchestration.

## 1. Concept-by-Concept Mapping (`databricks.yml` -> GCP)

| Databricks Asset Bundle (`databricks.yml`) | Google Cloud MLOps Equivalent in This Repo |
|---|---|
| `bundle.name` & `variables:` | `configs/defaults.yaml` + per-model `models/<name>/model.yaml` |
| `targets: dev / staging / prod` | Git branches (`stage`, `prod`, `main`) + GitHub Environments (`staging`, `production`) + Terraform vars |
| `resources.jobs.<job>.tasks` | **Option A:** KFP v2 DAG (`pipelines/training_pipeline.py`)<br/>**Option B:** Cloud Composer / Airflow DAG (`orchestration/composer_dag.py`) |
| `notebook_task` / `python_wheel_task` | Containerized KFP `@dsl.component` (`components/*.py`) on `mlops-components:latest` |
| `spark_python_task` / `job_clusters` | **Dataproc Serverless for Spark Batch** (`components/spark_preprocess.py` -> `components/spark_jobs/housing_pyspark_prep.py`, zero cluster sizing/warmup) |
| `condition_task` (if/else) | KFP `with dsl.If(...) / with dsl.Else()` (`pipelines/training_pipeline.py`) or Airflow `BranchPythonOperator` |
| `resources.registered_models` (Unity Catalog / MLflow) | **Vertex AI Model Registry** (`@champion`, `@challenger`) + `deployment/mlflow_registry_bridge.py` (mirrors MLflow Registry -> Vertex Registry) |
| `resources.model_serving_endpoints` | **Vertex AI Online Endpoints** (`90/10` canary split + BigQuery request-response logging) |
| `resources.quality_monitors` (Lakehouse Monitoring) | **Vertex AI Model Monitoring v2** (`components/configure_monitor.py` -> Pub/Sub -> Cloud Run `housing-ct-trigger`) |
| Service Principal + PAT / OAuth | Keyless **Workload Identity Federation (WIF)** (`cicd/main.tf`) + per-stage SAs (`terraform/main.tf`) |

---

## 2. Side-by-Side Translation Example

### Before: Databricks Asset Bundle (`databricks.yml`)
```yaml
bundle:
  name: housing-price-predictor

resources:
  jobs:
    housing_training_job:
      name: housing-training-${bundle.target}
      tasks:
        - task_key: spark_prep
          spark_python_task:
            python_file: src/housing_pyspark_prep.py
            parameters: ["--input", "dbfs:/mnt/raw/housing.csv", "--output", "dbfs:/mnt/prep/housing"]
        - task_key: train_and_eval
          depends_on: [{task_key: spark_prep}]
          notebook_task:
            notebook_path: notebooks/train_eval.py
        - task_key: register_if_passed
          depends_on: [{task_key: train_and_eval}]
          condition_task:
            op: EQUAL_TO
            left: "{{tasks.train_and_eval.values.promote}}"
            right: "true"
```

### After (Option A): Vertex AI Pipelines KFP v2 (`pipelines/training_pipeline.py`)
```python
@dsl.pipeline(name="vertex-mlops-training-pipeline")
def training_pipeline(project_id: str, region: str = "us-central1", max_rmse: float = 35000.0):
    ingest_task = ingest_data_op(source_uri="gs://YOUR_PROJECT_ID-mlops-demo/data/housing/sample_housing.csv")
    prep_task = validate_split_op(raw_dataset=ingest_task.outputs["raw_dataset"])
    train_task = train_model_op(train_dataset=prep_task.outputs["train_dataset"])
    eval_task = evaluate_gate_op(
        test_dataset=prep_task.outputs["test_dataset"],
        trained_model=train_task.outputs["trained_model"],
        max_rmse=max_rmse,
    )
    with dsl.If(eval_task.outputs["Output"] == "true", name="quality-gate-passed"):
        reg_task = register_model_op(trained_model=train_task.outputs["trained_model"])
        deploy_canary_op(registered_model_info=reg_task.outputs["registered_model_info"])
    with dsl.Else(name="quality-gate-rejected"):
        log_rejection_op(gate_decision=eval_task.outputs["gate_decision"])
```

### After (Option B): Managed Airflow / Cloud Composer (`orchestration/composer_dag.py`)
If your team standardizes on Apache Airflow across clouds, keep the KFP pipeline or submit Dataproc Serverless Spark + Vertex jobs directly from Airflow using `DataprocCreateBatchOperator` and `RunPipelineJobOperator` (see `orchestration/composer_dag.py` and `docs/ORCHESTRATION_TRADEOFFS.md`).

---

## 3. Migration Checklist & Official Google Cloud Migration Agent Skills
1. Copy model parameters and feature definitions from `databricks.yml` into `models/<model-name>/model.yaml`.
2. Move PySpark tasks into `components/spark_jobs/` and submit via Dataproc Serverless (`components/spark_preprocess.py`).
3. If retaining an existing MLflow Model Registry during transition, run `deployment/mlflow_registry_bridge.py` to mirror promoted `@champion` / `@challenger` versions into **Vertex AI Model Registry**.
4. Validate locally with `ruff check . && pytest tests/ -v && terraform -chdir=terraform validate`.
5. For automated translation of Databricks Jobs and proprietary `dbutils` code, see the companion skills in [**GoogleCloudPlatform/data-analytics-migration-agent**](https://github.com/GoogleCloudPlatform/data-analytics-migration-agent):
   - [`gcp-am-translate-dbx-jobs`](https://github.com/GoogleCloudPlatform/data-analytics-migration-agent/blob/main/skills/gcp-am-translate-dbx-jobs/SKILL.md)
   - [`gcp-am-map-proprietary-code-dbx`](https://github.com/GoogleCloudPlatform/data-analytics-migration-agent/blob/main/skills/gcp-am-map-proprietary-code-dbx/SKILL.md)
   - [`gcp-am-migrate-dbx-notebooks`](https://github.com/GoogleCloudPlatform/data-analytics-migration-agent/blob/main/skills/gcp-am-migrate-dbx-notebooks/SKILL.md)
   - [`gcp-am-migrate-dbx-jupyter-notebook`](https://github.com/GoogleCloudPlatform/data-analytics-migration-agent/blob/main/skills/gcp-am-migrate-dbx-jupyter-notebook/SKILL.md)

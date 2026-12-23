# MLOps Orchestration Trade-Offs on Google Cloud

When migrating ML and PySpark workflows from Databricks (Databricks Workflows / Databricks Asset Bundles) to Google Cloud, engineering teams typically evaluate three managed orchestration options — plus a hybrid pattern that combines them:

1. **Vertex AI Pipelines (Kubeflow Pipelines / KFP v2)** — *Serverless ML-native DAG orchestrator*
2. **Cloud Composer 3 (Managed Apache Airflow)** — *Enterprise data + cross-system DAG orchestrator*
3. **Dataproc Serverless Batches & Dataproc Workflow Templates (Managed Spark Workflows)** — *Spark-native multi-step DAG orchestrator*

---

## 1. Side-by-Side Comparison Matrix

| Dimension | Vertex AI Pipelines (KFP v2) | Cloud Composer 3 (Managed Airflow) | Dataproc Workflow Templates (Managed Spark Workflows) |
|---|---|---|---|
| **Primary Focus** | End-to-end ML lifecycle (`Prep -> Train -> Eval Gate -> Register -> Deploy -> Monitor`) | Enterprise-wide data engineering, multi-system scheduling, & cross-cloud orchestration | Chaining sequential/parallel PySpark, Spark SQL, & Hive jobs |
| **Infrastructure & Idle Cost** | **100% Serverless** (`$0.03` per pipeline run fee + container execution time; **`$0.00/hr` when idle**) | Managed Airflow environment (always-on base environment cost + autoscaling workers) | **$0.00/hr orchestrator fee**; bills only for Dataproc cluster / Serverless Spark execution time |
| **ML Metadata & Lineage** | **Built-in automatic artifact & execution lineage** in Vertex ML Metadata + **step caching (`Cache Hit`)** | Requires custom XComs / external lineage wiring (Dataplex / OpenLineage) | Job-level Spark logs & Cloud Monitoring only (no native ML artifact lineage or step caching) |
| **Portability & Lock-In** | Open-source **KFP v2 Python SDK**; business logic lives in standard Docker images (`components/*.py`) | Open-source **Apache Airflow DAGs** (`orchestration/composer_dag.py`); highest multi-cloud scheduler portability | GCP-specific YAML / `gcloud dataproc workflow-templates` API, though inner PySpark scripts are 100% portable |
| **Migration Effort from Databricks Workflows / DABs** | **Low–Medium** (1:1 mapping from DAB tasks to `@dsl.component` steps in `pipelines/training_pipeline.py`) | **Low** (if team already writes Airflow DAGs; uses `DataprocCreateBatchOperator` + `RunPipelineJobOperator`) | **Very Low for pure Spark DAGs** (chains PySpark scripts directly without writing KFP or Airflow Python wrappers) |

---

## 2. Deep Dive: What Are "Managed Spark Workflows" on Google Cloud?

In Databricks, a workflow often chains several PySpark notebooks or scripts together. On Google Cloud, there are **two ways** to run managed Spark workflows without managing permanent clusters:

### A. Dataproc Serverless for Spark Batches (Recommended for MLOps & Airflow/KFP Integration)
- Submits an individual PySpark script (`components/spark_jobs/housing_pyspark_prep.py`) via `BatchControllerClient.create_batch` (`components/spark_preprocess.py`), `DataprocPySparkBatchOp` (in KFP v2), or `DataprocCreateBatchOperator` (in Cloud Composer / Airflow).
- **Zero cluster management:** Google Cloud autoscales executors for the job and terminates them immediately on completion.
- **Best when:** Your workflow mixes **PySpark data preprocessing** with **non-Spark ML steps** (scikit-learn/XGBoost/PyTorch training, champion/challenger evaluation gating, Vertex AI Model Registry, and 90/10 canary endpoint deployment).

### B. Dataproc Workflow Templates (`gcloud dataproc workflow-templates`)
- A Spark-native parameterized DAG defined in YAML or Terraform (`google_dataproc_workflow_template`) that executes a graph of ordered PySpark / SparkSQL jobs (with `prerequisite_step_ids` dependencies) on an ephemeral managed cluster that is created at workflow start and deleted automatically at workflow completion.
- **Best when:** You have a **pure Spark ETL pipeline** (e.g., 5 chained PySpark transformations writing bronze -> silver -> gold tables) and do not need ML experiment tracking, step caching, or Model Registry promotion gates.

---

## 3. Minimizing Lock-In: The "Thin Wrapper, Portable Core" Pattern Used in This Repo

Regardless of whether you choose **Vertex AI Pipelines (KFP v2)** or **Cloud Composer (Airflow)** as the top-level scheduler, you can eliminate orchestrator lock-in by separating your code into two layers (as implemented in `components/`):

1. **Layer 1 — Pure Python / PySpark Functions (100% Portable, Zero Orchestrator Imports):**
   - `run_ingest_data(...)`, `run_validate_split(...)`, `run_train_model(...)`, `run_evaluate_gate(...)`, and `components/spark_jobs/housing_pyspark_prep.py`.
   - Callable from local CLI, `pytest`, Airflow `PythonOperator`, Kubernetes Jobs, or Databricks.
2. **Layer 2 — Thin Orchestrator Adapter (~15 lines per step):**
   - **For Vertex AI Pipelines:** `@dsl.component` wrappers in `components/*.py` composed in `pipelines/training_pipeline.py`.
   - **For Cloud Composer (Airflow):** `orchestration/composer_dag.py` triggers either individual tasks or invokes the compiled KFP v2 pipeline via `RunPipelineJobOperator`.

---

## 4. Recommended Architecture Decision Guide

* **Choose Vertex AI Pipelines (KFP v2) directly** (`pipelines/training_pipeline.py`) when:
  * You want **serverless scale-to-zero orchestration** (`$0/hr` idle cost), automatic **step execution caching** (`Cache Hit` on unchanged data steps), and native **Vertex ML Metadata lineage** from BigQuery/GCS -> Training -> Model Registry -> Endpoint.
* **Choose Cloud Composer (Airflow) calling Vertex AI Pipelines + Dataproc Serverless** (`orchestration/composer_dag.py`) when:
  * You already run an enterprise Airflow environment that coordinates upstream data ingestion (SAP, Salesforce, Pub/Sub, dbt/BigQuery) and want Airflow to trigger the ML training pipeline only after upstream tables land.
* **Choose Dataproc Workflow Templates** when:
  * You are migrating a pure multi-step Spark ETL job that has no downstream ML model registration or online endpoint deployment.

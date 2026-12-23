# MLOps Development Cycle — Housing Model Demo (Vertex AI MLOps Maturity)

Showcases an end-to-end demo of the Vertex AI development lifecycle using custom housing model data and decoupled serving container requirements.

This repo is a **baseline for operationalizing ML model development** on Google Cloud, demonstrating **MLOps maturity** in two levels:
* **Level 1 (Continuous Training & Monitoring)**, the MLOps train → evaluate → register → canary deploy → monitor → retrain loop on **Vertex AI Pipelines (KFP v2)**
* **Level 2 (CI/CD pipeline automation)**, the DevOps delivery pipeline with **GitHub Actions** and keyless **Workload Identity Federation (WIF)**

Each model lives in its own folder under `models/` (governed in **Vertex AI Model Registry**), so every model is trained, evaluated, deployed, and monitored independently. The shared KFP v2 pipeline (`pipelines/`) and components (`components/`) stay central and are pointed at a model with `--model-dir`. Add a model by adding a folder; Terraform discovers it automatically.

The primary example model (**`housing-price-predictor`**) trains a leak-free bundled `sklearn.pipeline.Pipeline` (`ColumnTransformer` + `HistGradientBoostingRegressor`) on the Ames Iowa Housing dataset, alongside a second multi-model example (**`retail-demand-forecast`**).

## The Flow

![mlops-flow.png](./notebooks/diagrams/mlops-flow.png)

Level 1 wraps the core ML lifecycle (*ingest → Pandera validate & leak-free split → train → evaluate against `@champion` → register → 90/10 canary deploy → Model Monitoring v2*) with an automated continuous-training trigger via Pub/Sub and Cloud Run (`housing-ct-trigger`).

Level 2 adds CI/CD around the pipeline and component code: opening a PR (`stage -> prod`) runs unit/schema/IAM tests and KFP v2 compilation (CI), then authenticates via keyless WIF, publishes the versioned pipeline template to Artifact Registry, and submits a serverless `PipelineJob` on Vertex AI (CD) — with a manual production approval sign-off.

# Getting Started

![repo-user-journey.png](./notebooks/diagrams/repo-user-journey.png)

**0. Clone this code repository in your user environment** <br>

**1. Update `configs/defaults.yaml`** — set `project_id`, `region`, and `github_repo` (your `owner/repo`).

Config has two layers both Terraform and the pipeline scripts read, so they never drift: `configs/defaults.yaml` (project id/region + Artifact Registry/BigQuery settings + the CI/CD repo) and each `models/<name>/model.yaml` (that model's features, target, hyperparameters, `max_rmse` gate threshold, and canary %).

**2. Choose your setup path (run EITHER)** — two independent paths set up the same platform:
- **Path A — Terraform (automated)** — stand up the whole platform as IaC.
- **Path B — Notebooks (intended for learning)** — step through each MLOps stage by hand.

### Path A — Terraform (automated)

L1 platform — `terraform/` declares the MLOps foundation as code (APIs, least-privilege service accounts + IAM, GCS artifact bucket, BigQuery dataset, Pub/Sub retrain topics, and per-model resources discovered automatically from `models/*/model.yaml`).

```bash
cd terraform
terraform init && terraform apply -var="project_id=YOUR_PROJECT_ID"
```

L2 CI/CD infra — the separate `cicd/` folder (keyless GitHub Actions WIF + Artifact Registry Docker & KFP repositories). The workflows (`ci.yml`, `cd.yml`, `pipeline.yml`) are committed and generic.

```bash
gh auth login                                  # once, if not already
terraform -chdir=cicd init && terraform -chdir=cicd apply -var="project_id=YOUR_PROJECT_ID"
```

### Path B — Notebooks (intended for learning)

Each notebook walks through the MLOps steps hands-on. This is a functional twin of Path A so you do **not** need to run Terraform first.

#### Level 1 — Continuous Training & Serving

**1. Create a custom decoupled serving container & validate data**
* [01-data-validation-and-training.ipynb](./notebooks/01-data-validation-and-training.ipynb) : Demonstrates how to build and push a custom FastAPI serving container (`serving/`) that does not bake in the model artifact. At runtime, the container dynamically loads the bundled `model.joblib` (`ColumnTransformer` + `HistGradientBoostingRegressor`) from `AIP_STORAGE_URI`, guaranteeing zero training-serving skew.

**2. Experiment & build the 7-step KFP v2 ML pipeline**
* [02-kfp-pipeline-and-experiments.ipynb](./notebooks/02-kfp-pipeline-and-experiments.ipynb) : Showcases the end-to-end 7-step Vertex AI Pipeline (`pipelines/training_pipeline.py`) leveraging the Ames Iowa Housing Data, Artifact Registry KFP template versioning, step execution caching (`CACHED` on Steps 1–2), `dsl.If`/`dsl.Else` quality gating, and **Vertex AI Experiments** (`housing-price-predictor-exp`).
* [02b-pipeline-python-definitions.ipynb](./notebooks/02b-pipeline-python-definitions.ipynb) : Self-contained KFP v2 Python walkthrough that defines all 7 `@component` steps (`ingest_data_op`, `validate_split_op`, `train_model_op`, `evaluate_gate_op`, `register_model_op`, `deploy_canary_op`, `configure_monitor_op`) and the `@dsl.pipeline` DAG inline in notebook cells before compiling and submitting to Vertex AI Pipelines.

**3. Model Registry aliases, 90/10 canary serving & rollback**
* [03-model-registry-and-canary-serving.ipynb](./notebooks/03-model-registry-and-canary-serving.ipynb) : Inspects single-parent model versioning in **Vertex AI Model Registry** (`@champion` vs. `@challenger`), tests the live 90/10 canary split on **Vertex AI Endpoints** (`/predict`) + Serverless Batch Prediction (`deployment/batch_predict.py`), and walks through promoting `@challenger` (`deployment/promote_champion.py`) or rolling back (`deployment/rollback_endpoint.py`).

**4. Model Monitoring v2 & Continuous Training trigger**
* [04-drift-monitoring-and-ct-trigger.ipynb](./notebooks/04-drift-monitoring-and-ct-trigger.ipynb) : Wires **Vertex AI Model Monitoring v2** over the BigQuery training baseline (`housing_baseline`) and live request-response logs (`housing_prediction_logs`), simulates feature drift (`deployment/simulate_drift.py`), and triggers automated retraining via Pub/Sub and Cloud Run (`deployment/ct_trigger_service/`).

#### Level 2 — CI/CD

**5. CI — automated unit, schema, KFP compile & IAM security gates**
* [05-ci-quality-and-security-gates.ipynb](./notebooks/05-ci-quality-and-security-gates.ipynb) : Runs the offline CI test suite (`tests/`) that `ci.yml` executes on every PR — checking Pandera schemas, leak-free splits, decoupled serving parity, KFP v2 DAG compilation, and deny-by-default IAM guardrails (`test_identity.py`). No cloud credentials needed.

**6. CD — keyless WIF build & pipeline execution**
* [06-cd-gitops-and-promotion.ipynb](./notebooks/06-cd-gitops-and-promotion.ipynb) : Provisions keyless WIF (`cicd/`) and walks through the `stage -> prod` PR flow (`pipeline.yml`: `ci.yml -> cd.yml`) that compiles/uploads the KFP v2 template to Artifact Registry, triggers the Vertex AI `PipelineJob`, and gates production promotion.

#### Cleanup

* [07-multi-model-scale-and-teardown.ipynb](./notebooks/07-multi-model-scale-and-teardown.ipynb) : Demonstrates multi-model horizontal scale (`models/retail-demand-forecast/`) and safely tears down active demo endpoints, monitors, and Cloud Run services (`RUN_TEARDOWN = False` by default).

---

**3. Create the GitHub Environments (Staging / Production)**

In repo **Settings → Environments**, configure `staging` and `production` (with a required reviewer on `production` to gate production promotion).

**4. Push changes & open a Pull Request (`stage -> prod`) → CI/CD triggers**

```bash
# 1. Switch to stage branch
git checkout stage && git pull --ff-only origin stage

# 2. Add or update a feature engineering component under components/features/ or tune models/<name>/model.yaml
pytest tests/ -v

# 3. Commit and push to stage
git add . && git commit -m "Add KFP v2 Serverless Spark feature preprocessing component" && git push origin stage
```

Then open a Pull Request (`base: prod <- compare: stage`) in GitHub (**no merge needed** to trigger CI/CD):
* **Open `stage -> prod` PR:** [https://github.com/behardja/mlops-maturity-simu/compare/prod...stage?expand=1](https://github.com/behardja/mlops-maturity-simu/compare/prod...stage?expand=1)
* **Watch GitHub Actions:** [https://github.com/behardja/mlops-maturity-simu/actions](https://github.com/behardja/mlops-maturity-simu/actions)

---

## Databricks-to-GCP Migration & Reference Guides

For teams migrating existing notebooks, PySpark jobs, MLflow tracking/registries, and Databricks Asset Bundles (`databricks.yml`) to Google Cloud:

| Topic | Reference Asset in This Repo | What It Covers |
|---|---|---|
| **Notebook -> Production Pipeline Skill** | [`skills/notebook-to-pipeline/SKILL.md`](./skills/notebook-to-pipeline/SKILL.md) | Reusable AI coding skill & playbook for refactoring Databricks/Jupyter notebooks (`dbutils`, `%run`, inline plots) into modular Python functions, non-root Docker containers, and KFP v2 / Airflow tasks. |
| **Databricks Asset Bundles (DABs) -> GCP Skill** | [`skills/dabs-to-gcp/SKILL.md`](./skills/dabs-to-gcp/SKILL.md) | 1:1 mapping from `databricks.yml` jobs, Spark tasks, and Unity Catalog models to Vertex AI Pipelines (KFP v2), Cloud Composer (Airflow), Dataproc Serverless Spark, and Terraform. |
| **Google Cloud Data Analytics Migration Agent Skills** | [`GoogleCloudPlatform/data-analytics-migration-agent`](https://github.com/GoogleCloudPlatform/data-analytics-migration-agent) | Official Google Cloud open-source agent skills for Databricks-to-GCP migration: [`gcp-am-migrate-dbx-jupyter-notebook`](https://github.com/GoogleCloudPlatform/data-analytics-migration-agent/blob/main/skills/gcp-am-migrate-dbx-jupyter-notebook/SKILL.md), [`gcp-am-migrate-dbx-notebooks`](https://github.com/GoogleCloudPlatform/data-analytics-migration-agent/blob/main/skills/gcp-am-migrate-dbx-notebooks/SKILL.md), [`gcp-am-map-proprietary-code-dbx`](https://github.com/GoogleCloudPlatform/data-analytics-migration-agent/blob/main/skills/gcp-am-map-proprietary-code-dbx/SKILL.md), and [`gcp-am-translate-dbx-jobs`](https://github.com/GoogleCloudPlatform/data-analytics-migration-agent/blob/main/skills/gcp-am-translate-dbx-jobs/SKILL.md). |
| **VS Code (Copilot), Workbench & Serverless Spark** | [`docs/WORKBENCH_VSCODE_AND_SPARK_GUIDE.md`](./docs/WORKBENCH_VSCODE_AND_SPARK_GUIDE.md) | Connecting local VS Code (retaining GitHub Copilot) to Vertex AI Workbench via IAP SSH or Cloud Code, interactive Spark Connect (`DataprocSessionTemplate`), and cost/idle-shutdown guardrails. |
| **Orchestration Trade-Offs (KFP vs. Airflow vs. Spark)** | [`docs/ORCHESTRATION_TRADEOFFS.md`](./docs/ORCHESTRATION_TRADEOFFS.md) | Decision matrix comparing **Vertex AI Pipelines (KFP v2)**, **Cloud Composer 3 (Managed Airflow)**, and **Dataproc Serverless Batches / Workflow Templates**, plus the thin-wrapper pattern to avoid lock-in. |
| **Workbench Auto-Idle Shutdown & Spark IaC** | [`terraform/workbench.tf`](./terraform/workbench.tf) | Terraform definitions for `google_workbench_instance` (`idle-shutdown-timeout`), `google_dataproc_session_template` (`idle_ttl = "1800s"`), and optional scale-to-zero Cloud Run MLflow Tracking Server. |
| **MLflow Registry -> Vertex Model Registry Bridge** | [`deployment/mlflow_registry_bridge.py`](./deployment/mlflow_registry_bridge.py) | CLI and FastAPI webhook service (`POST /webhook/mlflow-registry`) that mirrors models and `@champion` / `@challenger` aliases from MLflow Model Registry into Vertex AI Model Registry. |
| **Dataproc Serverless for Spark Preprocessing** | [`components/spark_preprocess.py`](./components/spark_preprocess.py) · [`housing_pyspark_prep.py`](./components/spark_jobs/housing_pyspark_prep.py) | Submits real Dataproc Serverless PySpark batches (`BatchControllerClient` / `DataprocPySparkBatchOp`) with fast local fallback for offline CI tests. |

## Prerequisites

Ensure the project environment, network settings, and service accounts used have the appropriate Google Cloud authentication and permissions to access the following services:
- `Vertex AI` (Pipelines, Experiments, Model Registry, Online/Batch Prediction, Model Monitoring v2)
- `Cloud Storage` & `BigQuery` (with `BigLake` for Iceberg tables)
- `Artifact Registry` (Docker & KFP repositories)
- `Cloud Run`, `Pub/Sub`, & `Cloud Monitoring` (for the Continuous Training loop)
- `IAM` (Workload Identity Federation, for the L2 keyless CI/CD path)

Local tooling:
- `gcloud` (with Application Default Credentials)
- `terraform`
- `gh` (GitHub CLI) — for the L2 CI/CD path
- `uv` or `pip` — install [requirements-dev.txt](./requirements-dev.txt) to run tests and compile pipelines locally

## Add a model

The repo scales horizontally by model folders under `models/` (see [`models/README.md`](./models/README.md) and [`docs/ONBOARDING_NEW_MODEL.md`](./docs/ONBOARDING_NEW_MODEL.md)):

1. **Create `models/<model-name>/`** (kebab-case) and copy `model.yaml` + `monitoring/{schema.yaml,alert.yaml}` from `models/housing-price-predictor/`.
2. **Define features, target, hyperparameters, and quality gate** (`max_rmse`, `min_r2`, `canary_traffic_pct`) in `models/<model-name>/model.yaml`.
3. **Re-run `terraform apply`** — `terraform/main.tf` discovers every `models/*/model.yaml` via `fileset()` and provisions its dedicated service account, Pub/Sub topic, and monitoring config automatically.
4. **Run the shared pipeline** by passing `--model-dir models/<model-name>` to `deployment/run_pipeline.py`, `deployment/promote_champion.py`, and `deployment/rollback_endpoint.py`.

# Repo Folder structure

```bash
.
├── models                                         : One folder per ML model (governed in Vertex AI Model Registry).
│   ├── housing-price-predictor                    : Primary L1/L2 example model (Ames Iowa Housing regression).
│   │   ├── model.yaml                             : Model contract (features, target, hyperparams, gate, canary %).
│   │   ├── data/sample_housing.csv                : 250-row housing dataset snapshot.
│   │   └── monitoring                             : Per-model drift & alert thresholds (schema.yaml, alert.yaml).
│   └── retail-demand-forecast                     : Second model proving horizontal multi-model scale.
├── components                                     : Custom dual-mode KFP v2 pipeline components.
│   ├── Dockerfile                                 : Container image packaging all component modules.
│   ├── requirements.txt                           : Runtime dependencies for KFP component execution.
│   ├── ingest_data.py                             : Step 1 — Ingest dataset snapshot into KFP artifact store.
│   ├── validate_split.py                          : Step 2 — Serverless Spark prep, Pandera validation & leak-free split.
│   ├── spark_preprocess.py                        : Dataproc Serverless for Spark batch launcher & KFP op helper.
│   ├── spark_jobs/housing_pyspark_prep.py         : PySpark feature engineering job executed on Dataproc Serverless.
│   ├── train_model.py                             : Step 3 — Fit bundled sklearn Pipeline & dual-log to Vertex + MLflow.
│   ├── evaluate_gate.py                           : Step 4 — Compute RMSE/MAE/R2, SVG HTML report & champion gate.
│   ├── register_model.py                          : Step 5 — Register version under parent model with aliases.
│   ├── deploy_canary.py                           : Step 6 — Deploy 90/10 canary split with BQ prediction logging.
│   ├── configure_monitor.py                       : Step 7 — Configure Vertex AI Model Monitoring v2 & 12h schedule.
│   └── features                                   : Pluggable KFP v2 feature engineering components.
├── pipelines                                      : Vertex AI Pipeline (KFP v2) definitions & compiler.
│   ├── training_pipeline.py                       : Full 7-step @dsl.pipeline with caching & dsl.If/dsl.Else gate.
│   └── compile_pipeline.py                        : Compiles pipeline YAML and uploads to Artifact Registry KFP repo.
├── serving                                        : Decoupled FastAPI prediction container (loads AIP_STORAGE_URI).
│   ├── Dockerfile                                 : Non-root Python 3.12 serving container image.
│   ├── app.py                                     : GET /health and POST /predict endpoints with zero skew.
│   └── requirements.txt                           : Serving container dependencies.
├── deployment                                     : Operational CLIs, MLflow bridge, and CT trigger service.
│   ├── run_pipeline.py                            : Submits a PipelineJob to Vertex AI Pipelines.
│   ├── promote_champion.py                        : Promotes @challenger to 100% @champion traffic.
│   ├── rollback_endpoint.py                       : Instant 100% traffic rollback to previous @champion.
│   ├── test_endpoint.py                           : Sends live sample prediction requests to the Vertex Endpoint.
│   ├── batch_predict.py                           : Launches Serverless Batch Prediction from Model Registry.
│   ├── simulate_drift.py                          : Injects shifted feature distributions & publishes CT trigger.
│   ├── mlflow_registry_bridge.py                  : CLI & FastAPI webhook mirroring MLflow Registry -> Vertex Registry.
│   ├── mlflow_server                              : Serverless Cloud Run MLflow Tracking Server (GCS-backed).
│   └── ct_trigger_service                         : Cloud Run service invoked by Pub/Sub drift alerts to retrain.
├── skills                                         : Reusable AI migration skills (notebook-to-pipeline, dabs-to-gcp).
├── orchestration/composer_dag.py                  : Optional Cloud Composer / Airflow DAG triggering KFP & Spark runs.
├── connectors                                     : Cross-cloud ingestion patterns (Snowflake, Unity Catalog, AWS S3).
├── terraform                                      : Path A — L1 MLOps platform & Workbench idle-shutdown IaC.
├── cicd                                           : Path A — L2 keyless GitHub Actions WIF & Artifact Registry IaC.
├── .github/workflows                              : GitHub Actions CI/CD workflows (ci.yml, cd.yml, pipeline.yml).
├── notebooks                                      : Path B — Step-by-step notebooks (01–07) & architecture diagrams.
├── docs                                           : Architecture, VS Code/Workbench/Spark, & orchestration guides.
├── tests                                          : Offline CI test suite (models, components, serving, KFP, IAM).
├── configs/defaults.yaml                          : Central GCP project, region, registry, and CI/CD defaults.
└── cloudbuild.yaml                                : Cloud Build configuration for building component & serving images.
```

# References
* [Ames Iowa Housing Dataset](https://github.com/melindaleung/Ames-Iowa-Housing-Dataset)
* [Vertex AI Pipelines (KFP v2)](https://cloud.google.com/vertex-ai/docs/pipelines/introduction) · [Vertex AI Model Registry](https://cloud.google.com/vertex-ai/docs/model-registry/introduction)
* [Vertex AI Model Monitoring v2](https://cloud.google.com/vertex-ai/docs/model-monitoring/overview)
* [Workload Identity Federation with Deployment Pipelines](https://cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines)
* Structurally modeled on [housing-model-mlops](https://github.com/behardja/housing-model-mlops) and [agent-ops-maturity](https://github.com/behardja/agent-ops-maturity).

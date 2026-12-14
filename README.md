# Vertex AI MLOps Maturity Reference (`vertex-mlops-maturity`)

An end-to-end, production-grade reference architecture for tabular Machine Learning Operations on Google Cloud **Vertex AI**. Built to modernize traditional notebook-driven ML pipelines into an automated, leak-free, multi-model MLOps platform covering **CI/CD, Continuous Training (CT), Model Registry versioning, Canary Serving, BigQuery Request-Response Logging, and Model Monitoring v2**.

---

## Architecture Overview

```text
  Data Sources (GCS / BigQuery / Snowflake / Unity Catalog / S3)
                             │
                             ▼
  ┌─────────────────────────────────────────────────────────────────────┐
  │            Vertex AI Pipelines (KFP v2 — 7-Step DAG)                │
  │                                                                     │
  │  [1. Ingest] ─▶ [2. Pandera Validate & Leak-Free Split]             │
  │                         │ (writes BQ training baseline)             │
  │                         ▼                                           │
  │  [3. Train sklearn Pipeline] ─▶ Vertex AI Experiments               │
  │        (ColumnTransformer + HistGradientBoostingRegressor)          │
  │                         │                                           │
  │                         ▼                                           │
  │  [4. Evaluate Quality Gate] ─▶ Interactive SVG Residual HTML Report │
  │          │                               │                          │
  │     PASS │ (RMSE <= max_rmse)       FAIL │                          │
  │          ▼                               ▼                          │
  │  [5. Model Registry]            [5b. Log Rejection]                 │
  │      (@champion / @challenger)                                      │
  │          │                                                          │
  │          ▼                                                          │
  │  [6. Deploy Canary Endpoint] ─▶ Decoupled FastAPI Container         │
  │      (100% v1, or 90% @champion / 10% @challenger + BQ Logs)        │
  │          │                                                          │
  │          ▼                                                          │
  │  [7. Vertex AI Model Monitoring v2] ─▶ Pub/Sub CT Retrain Trigger   │
  └─────────────────────────────────────────────────────────────────────┘
```

### Key Engineering Improvements
- **Zero Data Leakage:** Pandera schema validation and `train_test_split` execute strictly before imputation, scaling, or encoding.
- **Zero Training-Serving Skew:** Preprocessing (`SimpleImputer`, `StandardScaler`, `OneHotEncoder(handle_unknown="ignore")`) is serialized inside a single `sklearn.pipeline.Pipeline` (`model.joblib`). The decoupled FastAPI serving container accepts raw domain JSON directly.
- **Safe Releases:** Single `parent_model` lineage in Vertex AI Model Registry with `@champion` and `@challenger` aliases, 90/10 canary splits, one-command promotion (`deployment/promote_champion.py`), and instant rollback (`deployment/rollback_endpoint.py`).
- **Keyless Security & Least Privilege:** GitHub Actions authenticates exclusively via Workload Identity Federation (WIF); `tests/test_identity.py` enforces deny-by-default IAM allowlists and forbids `google_service_account_key` across all Terraform modules.
- **Multi-Model Horizontal Scale:** Drop a new folder under `models/<model-name>/` — CI tests, KFP v2 pipelines, operational CLIs, and Terraform IaC automatically pick it up.

---

## Repository Structure

```text
vertex-mlops-maturity/
├── configs/defaults.yaml               # Project-wide GCP & CI/CD defaults
├── models/                             # Pluggable model folders (auto-discovered)
│   ├── housing-price-predictor/        # Ames residential regression model + 250-row CSV
│   └── retail-demand-forecast/         # Store/SKU weekly demand forecast + 250-row CSV
├── components/                         # 7 dual-mode KFP v2 components + Dockerfile
├── pipelines/                          # KFP v2 DAG + Artifact Registry compiler/uploader
├── serving/                            # Decoupled FastAPI container (GET /health, POST /predict)
├── deployment/                         # CLIs + Cloud Run Pub/Sub CT trigger service
├── orchestration/composer_dag.py       # Cloud Composer 2 / Airflow scheduled CT DAG
├── connectors/                         # Snowflake, Unity Catalog Delta, AWS S3 -> GCS patterns
├── terraform/ & cicd/                  # Modular IaC + keyless GitHub Actions WIF
├── .github/workflows/                  # ci.yml, cd.yml, pipeline.yml (stage -> prod PRs)
├── notebooks/01..07                    # Hands-on MLOps maturity walkthrough notebooks
├── skills/add-model.md                 # Repeatable model onboarding playbook
└── tests/                              # Offline CI suite (models, components, serving, KFP, IAM)
```

---

## Live Demo Walkthrough (`stage -> prod` GitOps Flow)

Open the self-contained presenter walkthrough guide: [`docs/demo_walkthrough_v2.html`](docs/demo_walkthrough_v2.html).

### Step 1 — Tune Model or Add Feature Skill on `stage`

**1A · Switch to `stage` branch:**
```bash
cd ~/@ME/mlops-sim/vertex-mlops-maturity && git checkout stage && git pull --ff-only origin stage
```

**1B · Launch AGY CLI and run `/model-tuner` (or `/skill-builder`):**
```bash
agy --model gemini-4-hydrogen-low
```
Paste inside AGY CLI:
```text
/model-tuner create a new model tuning profile under models/housing-price-predictor/tuning/ that tunes HistGradientBoostingRegressor learning_rate and max_depth while preserving the max_rmse=45000 quality gate and 10% canary split.
```
*(Or: `/skill-builder create a new retail promo demand feature engineering skill under skills/ that preserves leak-free train/test split and Pandera schema validation.`)*

**1C · Commit and push to `stage`:**
```bash
git add . && git commit -m "Add housing GBM tuning profile and feature engineering skill" && git push origin stage
```

### Step 2 — Open `stage -> prod` Pull Request (No Merge Needed)
- Open in GitHub Web UI: **[Compare `prod...stage` & Create Pull Request](https://github.com/behardja/vertex-mlops-maturity/compare/prod...stage?expand=1)** (`base: prod` <- `compare: stage`).

### Step 3 — Watch Keyless WIF CI + CD Turn On
- **GitHub Actions:** https://github.com/behardja/vertex-mlops-maturity/actions (`CI` runs `ruff`, `pytest`, and KFP v2 compilation; `CD` authenticates via keyless WIF, uploads the versioned KFP template to Artifact Registry, and triggers the Vertex AI `PipelineJob`).

### Step 4 — Verified Live Google Cloud Resources (`sandbox-401718`, `us-central1`)

| MLOps Surface | Verified Resource ID / Name | Cloud Console Link |
|---|---|---|
| **Vertex AI Pipelines (All Runs)** | `vertex-mlops-training-pipeline` | [Open Pipelines](https://console.cloud.google.com/vertex-ai/pipelines/runs?project=sandbox-401718) |
| **Run #1 — Champion Baseline (`v1`)** | `v1-champion-baseline` (`SUCCEEDED`, 7/7 steps) | [Open Run #1](https://console.cloud.google.com/vertex-ai/locations/us-central1/pipelines/runs/v1-champion-baseline?project=sandbox-401718) |
| **Run #2 — Challenger Tuned (`v2`, Cache Hit)** | `v2-challenger-tuned` (`SUCCEEDED`, Steps 1–2 `CACHED`) | [Open Run #2](https://console.cloud.google.com/vertex-ai/locations/us-central1/pipelines/runs/v2-challenger-tuned?project=sandbox-401718) |
| **Run #3 — Gate Rejection (`dsl.Else`)** | `v3-rejected-candidate` (`SUCCEEDED`, `max_rmse=5000` rejected) | [Open Run #3](https://console.cloud.google.com/vertex-ai/locations/us-central1/pipelines/runs/v3-rejected-candidate?project=sandbox-401718) |
| **Vertex AI Experiments** | `housing-price-predictor-exp` (`RMSE=23,444.61`, `R2=0.9250`) | [Open Experiments](https://console.cloud.google.com/vertex-ai/experiments/locations/us-central1/experiments/housing-price-predictor-exp/runs?project=sandbox-401718) |
| **Vertex AI Model Registry** | `models/2697507192969363456` (`v1` `@champion`, `v2` `@challenger`) | [Open Model Registry](https://console.cloud.google.com/vertex-ai/models/locations/us-central1/models/2697507192969363456/versions?project=sandbox-401718) |
| **Vertex AI Online Endpoint (90/10 Canary)** | `endpoints/5472784492638765056` (`90%` `v1` / `10%` `v2`) | [Open Endpoint](https://console.cloud.google.com/vertex-ai/online-prediction/locations/us-central1/endpoints/5472784492638765056?project=sandbox-401718) |
| **Vertex AI Model Monitoring v2** | `modelMonitors/2141773884116959232` (Schedule `157109216492912640`, Job `2202190948551622656`) | [Open Model Monitoring](https://console.cloud.google.com/vertex-ai/model-monitoring/locations/us-central1/model-monitors/2141773884116959232?project=sandbox-401718) |
| **Artifact Registry (KFP Templates)** | `mlops-pipelines/vertex-mlops-training-pipeline` (`v1`, `staging`, `prod`, `latest`) | [Open KFP Registry](https://console.cloud.google.com/artifacts/kfp/sandbox-401718/us-central1/mlops-pipelines?project=sandbox-401718) |
| **Artifact Registry (Docker Images)** | `mlops-containers/{mlops-components,mlops-serving,ct-trigger}` | [Open Docker Registry](https://console.cloud.google.com/artifacts/docker/sandbox-401718/us-central1/mlops-containers?project=sandbox-401718) |
| **BigQuery Baseline & Prediction Logs** | `sandbox-401718:mlops_demo.{housing_baseline,housing_prediction_logs}` | [Open BigQuery](https://console.cloud.google.com/bigquery?project=sandbox-401718) |
| **Cloud Run CT Trigger & Pub/Sub Push** | `housing-ct-trigger` (`https://housing-ct-trigger-ocfsaynada-uc.a.run.app`) <- `housing-price-predictor-retrain` | [Open Cloud Run](https://console.cloud.google.com/run/detail/us-central1/housing-ct-trigger/metrics?project=sandbox-401718) |

**Reset `stage` Between Rehearsals:**
```bash
cd ~/@ME/mlops-sim/vertex-mlops-maturity && git checkout stage && git reset --hard origin/prod && git push --force-with-lease origin stage
```

---

## Local CLI Operations

### 1. Local Development & Verification (Zero GCP Credentials Needed)

```bash
uv sync
uv run ruff check .
uv run pytest tests/ -v
uv run python pipelines/compile_pipeline.py --output build/training_pipeline.yaml
```

### 2. Build Containers & Submit Live Vertex AI Pipeline

```bash
make build-images
make compile-upload
make run-pipeline MODEL=housing-price-predictor
```

### 3. Canary Operations, Drift Simulation & Continuous Training

```bash
# Test live endpoint with raw domain JSON
uv run python deployment/test_endpoint.py --model-dir models/housing-price-predictor

# Simulate feature drift & publish Pub/Sub CT trigger
uv run python deployment/simulate_drift.py --model-dir models/housing-price-predictor --send-endpoint --publish-pubsub

# Promote @challenger (10% -> 100% @champion) or rollback instantly
uv run python deployment/promote_champion.py --model-dir models/housing-price-predictor
uv run python deployment/rollback_endpoint.py --model-dir models/housing-price-predictor
```

---

## Walkthrough Notebooks

1. `notebooks/01-data-validation-and-training.ipynb` — Pandera validation, leak-free split, and pipeline training.
2. `notebooks/02-kfp-pipeline-and-experiments.ipynb` — KFP v2 compilation, Artifact Registry KFP upload, and Vertex Experiments.
3. `notebooks/03-model-registry-and-canary-serving.ipynb` — Decoupled FastAPI serving, `@champion`/`@challenger` aliases, and 90/10 canary splits.
4. `notebooks/04-drift-monitoring-and-ct-trigger.ipynb` — BigQuery request-response logging, drift simulation, and Pub/Sub CT triggers.
5. `notebooks/05-ci-quality-and-security-gates.ipynb` — Offline unit tests, KFP compilation validation, and deny-by-default IAM tests.
6. `notebooks/06-cd-gitops-and-promotion.ipynb` — Keyless WIF GitOps (`stage -> prod` PRs), promotion, and rollback.
7. `notebooks/07-multi-model-scale-and-teardown.ipynb` — Multi-model onboarding (`retail-demand-forecast`), batch prediction, and cleanup.

---

## Clean Teardown Runbook

To remove active cost-bearing demo resources in `sandbox-401718` after the presentation while preserving shared project infrastructure:

```bash
# 1. Undeploy models and delete the online Vertex AI Endpoint
gcloud ai endpoints undeploy-model 5472784492638765056 --project=sandbox-401718 --region=us-central1 --deployed-model-id=3552269731425681408 --quiet
gcloud ai endpoints undeploy-model 5472784492638765056 --project=sandbox-401718 --region=us-central1 --deployed-model-id=4329140667147091968 --quiet
gcloud ai endpoints delete 5472784492638765056 --project=sandbox-401718 --region=us-central1 --quiet

# 2. Delete Model Monitoring v2 schedule & monitor, Cloud Run CT service, and Pub/Sub subscription
gcloud run services delete housing-ct-trigger --project=sandbox-401718 --region=us-central1 --quiet
gcloud pubsub subscriptions delete housing-price-predictor-retrain-push --project=sandbox-401718 --quiet
```

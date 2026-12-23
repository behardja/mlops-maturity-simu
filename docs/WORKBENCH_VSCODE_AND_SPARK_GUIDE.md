# Vertex AI Workbench, VS Code (GitHub Copilot), & Serverless Spark Guide

This guide addresses three common day-to-day developer workflow questions when migrating from Databricks to Google Cloud:
1. **How data scientists connect local VS Code (with GitHub Copilot) to Vertex AI Workbench.**
2. **How to run interactive and batch Serverless Spark (`PySpark`) jobs without managing clusters.**
3. **How Vertex AI Workbench and Serverless Spark billing work — and how to enforce automated idle shutdown via Terraform.**

---

## 1. Connecting Local VS Code to Vertex AI Workbench (Keeping GitHub Copilot)

Data scientists do **not** have to give up local VS Code, custom keybindings, or **GitHub Copilot** extensions when moving to Vertex AI Workbench. All local VS Code extensions run seamlessly against the remote Workbench Python/Spark kernel using either of two supported methods:

### Method A — Remote-SSH over Cloud IAP Tunnel (Full VS Code Remote Development)
Vertex AI Workbench instances sit behind **Identity-Aware Proxy (IAP)** with no public IP required (`disable_public_ip = true` in `terraform/workbench.tf`).

1. **Install Prerequisites Locally:**
   - Google Cloud CLI (`gcloud init && gcloud auth login`)
   - VS Code **Remote - SSH** extension (`ms-vscode-remote.remote-ssh`)
2. **Generate an SSH Config Entry via `gcloud`:**
   ```bash
   gcloud compute config-ssh --project=YOUR_PROJECT_ID
   ```
   Or connect directly via an IAP tunnel:
   ```bash
   gcloud compute ssh mlops-workbench-instance \
     --project=YOUR_PROJECT_ID \
     --zone=us-central1-a \
     --tunnel-through-iap
   ```
3. **Open in Local VS Code:**
   - Press `Cmd+Shift+P` / `Ctrl+Shift+P` -> **Remote-SSH: Connect to Host...** -> select the Workbench host.
   - Your local **GitHub Copilot**, **Ruff**, **Pytest**, and **Jupyter** extensions execute directly inside the remote Workbench filesystem and virtualenv.

### Method B — Google Cloud Code / Colab Enterprise VS Code Extension
If you only need to attach local VS Code `.ipynb` notebooks to a remote GCP runtime without a full SSH session:
1. Install the **Google Cloud Code** (or **Colab Enterprise**) extension in VS Code.
2. Open any `.ipynb` file -> click **Select Kernel** (top right) -> choose **Vertex AI Workbench / Colab Enterprise Runtime** -> authenticate with your Google Cloud identity.

---

## 2. Developing with Dataproc Serverless for Spark (`PySpark`)

Approximately 70% of Databricks workloads use PySpark. On Google Cloud, **Dataproc Serverless for Spark** runs PySpark workloads with **zero cluster provisioning, zero node sizing, and $0.00/hr idle cost**.

### Pattern 1 — Interactive Development in VS Code / Workbench via Spark Connect
Using `google-cloud-spark-connect` and our Terraform-provisioned `DataprocSessionTemplate` (`terraform/workbench.tf`), notebook cells execute interactively on ephemeral Serverless Spark executors:

```python
from google.cloud.dataproc_spark_connect import DataprocSparkSession
from google.cloud.dataproc_v1 import Session

# Attaches to an auto-scaling Serverless Spark session that auto-terminates after 30m idle
spark = (
    DataprocSparkSession.builder
    .appName("interactive-housing-eda")
    .dataprocSessionConfig(
        Session(
            session_template=(
                "projects/YOUR_PROJECT_ID/locations/us-central1/"
                "sessionTemplates/serverless-spark-workbench-template"
            )
        )
    )
    .getOrCreate()
)

df = spark.read.csv("gs://YOUR_PROJECT_ID-mlops-demo/data/housing-price-predictor/sample_housing.csv", header=True, inferSchema=True)
df.groupBy("Neighborhood").avg("SalePrice").show(5)
```

### Pattern 2 — Ephemeral Serverless Spark Batch Jobs in CI/CD & Pipelines
Once interactive notebook logic is ready for production, extract it into `components/spark_jobs/housing_pyspark_prep.py` and submit it as a serverless batch job — either from the CLI or from Step 2 of the KFP v2 pipeline (`components/spark_preprocess.py`):

```bash
gcloud dataproc batches submit pyspark \
  gs://YOUR_PROJECT_ID-mlops-demo/spark/housing_pyspark_prep.py \
  --batch=housing-pyspark-prep-v1 \
  --region=us-central1 \
  --project=YOUR_PROJECT_ID \
  --deps-bucket=gs://YOUR_PROJECT_ID-mlops-demo \
  -- \
  --input-uri=gs://YOUR_PROJECT_ID-mlops-demo/data/housing-price-predictor/sample_housing.csv \
  --output-uri=gs://YOUR_PROJECT_ID-mlops-demo/spark/preprocessed_housing
```
As soon as the batch finishes (`SUCCEEDED`), Dataproc Serverless tears down all Spark executors immediately (`$0.00/hr`).

---

## 3. Cost Controls & Automated Idle Shutdown (`terraform/workbench.tf`)

A common operational question is: *"If a developer leaves a notebook open over the weekend, do both the Workbench VM and the Spark cluster stay running?"*

In this repository (`terraform/workbench.tf`), **two independent auto-shutdown guardrails** prevent runaway weekend billing:

| Compute Layer | How It Is Billed | Automated Idle Shutdown Guardrail in `terraform/workbench.tf` |
|---|---|---|
| **1. Vertex AI Workbench Instance** (`google_workbench_instance`) | Per-second GCE VM + persistent disk while `ACTIVE` (only storage is billed when `STOPPED`) | `idle-shutdown = "true"` and `idle-shutdown-timeout = "60"` (auto-stops the VM after 60 minutes of CPU/kernel inactivity) |
| **2. Interactive Serverless Spark Session** (`google_dataproc_session_template`) | Per-DCU-second only while a Spark session is active (`$0` when terminated) | `idle_ttl = "1800s"` (auto-terminates the Serverless Spark session after 30 minutes of no Spark queries, even if the notebook tab stays open) |
| **3. Serverless Spark Batch Job** (`DataprocBatch`) | Per-DCU-second strictly for the duration of the batch job (~60–90s) | Ephemeral by design — executors spin down the instant `housing_pyspark_prep.py` exits |

### Deploying the Workbench + Spark Session Guardrails with Terraform
```bash
terraform -chdir=terraform init
terraform -chdir=terraform apply \
  -var="project_id=YOUR_PROJECT_ID" \
  -var="enable_workbench=true" \
  -var="workbench_idle_timeout_minutes=60"
```

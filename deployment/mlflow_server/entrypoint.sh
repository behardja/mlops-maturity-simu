#!/usr/bin/env bash
set -euo pipefail

BACKEND_DIR="${MLFLOW_BACKEND_DIR:-/mnt/gcs/mlflow/mlruns}"
ARTIFACT_ROOT="${MLFLOW_ARTIFACT_ROOT:-gs://YOUR_PROJECT_ID-mlops-demo/mlflow/artifacts}"
mkdir -p "$BACKEND_DIR"

export MLFLOW_SERVER_ALLOWED_HOSTS="*"

exec mlflow server \
  --host 0.0.0.0 \
  --port "${PORT:-8080}" \
  --workers 1 \
  --backend-store-uri "file://${BACKEND_DIR}" \
  --default-artifact-root "${ARTIFACT_ROOT}" \
  --serve-artifacts

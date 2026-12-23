"""Cloud Run Pub/Sub push subscriber triggering Vertex AI KFP v2 Continuous Training."""

from __future__ import annotations

import base64
import json
import logging
import os
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, HTTPException, Request

logger = logging.getLogger("ct_trigger_service")
logging.basicConfig(level=logging.INFO)

PROJECT_ID = os.environ.get("GCP_PROJECT_ID", "YOUR_PROJECT_ID")
REGION = os.environ.get("GCP_REGION", "us-central1")
PIPELINE_ROOT = os.environ.get(
    "PIPELINE_ROOT", "gs://YOUR_PROJECT_ID-mlops-demo/pipeline_root"
)
PIPELINE_SA = os.environ.get(
    "PIPELINE_SERVICE_ACCOUNT",
    "mlops-cd-deployer@YOUR_PROJECT_ID.iam.gserviceaccount.com",
)
DEFAULT_TEMPLATE_URI = os.environ.get(
    "PIPELINE_TEMPLATE_URI",
    "https://us-central1-kfp.pkg.dev/YOUR_PROJECT_ID/mlops-pipelines/vertex-mlops-training-pipeline/latest",
)

app = FastAPI(title="Vertex AI Continuous Training Trigger Service", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "project_id": PROJECT_ID, "region": REGION}


def decode_pubsub_envelope(body: dict[str, Any]) -> dict[str, Any]:
    """Decode a Cloud Run Pub/Sub push envelope or accept direct JSON payloads."""
    if "message" in body and isinstance(body["message"], dict):
        raw_data = body["message"].get("data", "")
        if not raw_data:
            raise ValueError("Pub/Sub message.data is empty.")
        decoded = base64.b64decode(raw_data).decode("utf-8")
        return json.loads(decoded)
    return body


@app.post("/")
async def handle_ct_event(request: Request) -> dict[str, Any]:
    try:
        envelope = await request.json()
        payload = decode_pubsub_envelope(envelope)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid Pub/Sub event payload: {exc}") from exc

    model_name = payload.get("model_name", "housing-price-predictor")
    reason = payload.get("reason", "scheduled_or_drift_retrain")
    template_uri = payload.get("template_uri", DEFAULT_TEMPLATE_URI)
    parameter_values = payload.get("parameter_values", {})

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    display_name = f"ct-{model_name}-{stamp}"
    resolved_params: dict[str, Any] = {
        "project_id": PROJECT_ID,
        "region": REGION,
        "model_display_name": model_name,
        "endpoint_display_name": f"{model_name}-endpoint",
        "source_uri": f"gs://{PROJECT_ID}-mlops-demo/data/{model_name}/sample_housing.csv",
        "serving_image_uri": f"{REGION}-docker.pkg.dev/{PROJECT_ID}/mlops-containers/mlops-serving:latest",
        "numeric_features_json": json.dumps(
            ["LotFrontage", "LotArea", "OverallQual", "YearBuilt", "GrLivArea", "GarageCars"]
        ),
        "categorical_features_json": json.dumps(["SaleType", "Neighborhood"]),
        "target_column": "SalePrice",
        "git_sha": "pubsub-ct",
        "run_name": display_name,
        "skip_endpoint_wait": True,
    }
    resolved_params.update(parameter_values)

    if os.environ.get("DRY_RUN", "").lower() == "true":
        return {
            "status": "DRY_RUN_ACCEPTED",
            "display_name": display_name,
            "model_name": model_name,
            "reason": reason,
            "template_uri": template_uri,
        }

    from google.cloud import aiplatform

    aiplatform.init(project=PROJECT_ID, location=REGION)
    job = aiplatform.PipelineJob(
        display_name=display_name,
        template_path=template_uri,
        pipeline_root=PIPELINE_ROOT,
        parameter_values=resolved_params,
        enable_caching=True,
        labels={"trigger": "pubsub-ct", "model": model_name},
    )
    job.submit(service_account=PIPELINE_SA, experiment=f"{model_name}-exp")
    logger.info("Submitted CT PipelineJob %s for model=%s (%s)", job.resource_name, model_name, reason)

    return {
        "status": "SUBMITTED",
        "resource_name": job.resource_name,
        "dashboard_uri": job._dashboard_uri(),
        "model_name": model_name,
        "reason": reason,
    }

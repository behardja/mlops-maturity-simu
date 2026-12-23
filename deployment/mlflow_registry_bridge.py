"""MLflow Model Registry -> Vertex AI Model Registry synchronization bridge.

Provides two operational modes for teams migrating from Databricks / OSS MLflow:
1. CLI sync (`python deployment/mlflow_registry_bridge.py --mlflow-model-name housing-price-predictor --alias champion`)
2. Event-driven FastAPI webhook receiver (`POST /webhook/mlflow-registry`) handling MLflow
   `MODEL_VERSION_ALIAS_CREATED`, `MODEL_VERSION_TAG_SET`, and `MODEL_VERSION_CREATED` events.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

logger = logging.getLogger("mlflow_registry_bridge")
logging.basicConfig(level=logging.INFO)

SUPPORTED_WEBHOOK_EVENTS = {
    "MODEL_VERSION_ALIAS_CREATED",
    "MODEL_VERSION_TAG_SET",
    "MODEL_VERSION_CREATED",
}


class MlflowRegistryWebhookEvent(BaseModel):
    event: str = Field(..., description="MLflow webhook event type")
    model_name: str = Field(..., min_length=1)
    version: str = Field(default="1")
    alias: str = Field(default="challenger")
    run_id: str = Field(default="")
    source: str = Field(default="")
    metrics: dict[str, float] = Field(default_factory=dict)


def _sanitize_label(val: str) -> str:
    cleaned = re.sub(r"[^a-z0-9_-]", "-", str(val).lower()).strip("-")
    return cleaned[:63] or "unknown"


from deployment import load_yaml_with_env  # noqa: E402


def _load_defaults(config_path: Path | None = None) -> dict[str, Any]:
    target = config_path or (REPO_ROOT / "configs" / "defaults.yaml")
    return load_yaml_with_env(target)


def resolve_mlflow_model_version(
    mlflow_model_name: str,
    version: str = "",
    alias: str = "champion",
    tracking_uri: str = "",
    client: Any | None = None,
) -> dict[str, Any]:
    """Query MLflow Model Registry for the requested model version or alias metadata."""
    if client is None:
        import mlflow
        from mlflow.tracking import MlflowClient

        resolved_uri = tracking_uri or os.environ.get("MLFLOW_TRACKING_URI", "")
        if resolved_uri:
            mlflow.set_tracking_uri(resolved_uri)
        client = MlflowClient(tracking_uri=resolved_uri or None)

    if version:
        mv = client.get_model_version(name=mlflow_model_name, version=str(version))
    else:
        mv = client.get_model_version_by_alias(name=mlflow_model_name, alias=alias)

    run_metrics: dict[str, float] = {}
    if getattr(mv, "run_id", ""):
        try:
            run = client.get_run(mv.run_id)
            run_metrics = {k: float(v) for k, v in (run.data.metrics or {}).items()}
        except Exception as exc:
            logger.warning("Could not fetch MLflow run %s metrics: %s", mv.run_id, exc)

    return {
        "model_name": mlflow_model_name,
        "mlflow_version": str(mv.version),
        "alias": alias or "challenger",
        "run_id": str(getattr(mv, "run_id", "")),
        "artifact_uri": str(getattr(mv, "source", "")),
        "metrics": run_metrics,
    }


def sync_mlflow_version_to_vertex(
    mlflow_model_name: str,
    project_id: str,
    region: str,
    serving_image_uri: str,
    version: str = "",
    alias: str = "champion",
    artifact_uri_override: str = "",
    run_id_override: str = "",
    metrics_override: dict[str, float] | None = None,
    tracking_uri: str = "",
    mlflow_client: Any | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Mirror an MLflow Model Registry version into Vertex AI Model Registry."""
    if artifact_uri_override:
        meta = {
            "model_name": mlflow_model_name,
            "mlflow_version": str(version or "1"),
            "alias": alias or "challenger",
            "run_id": run_id_override or "mlflow-webhook-run",
            "artifact_uri": artifact_uri_override,
            "metrics": metrics_override or {},
        }
    else:
        meta = resolve_mlflow_model_version(
            mlflow_model_name=mlflow_model_name,
            version=version,
            alias=alias,
            tracking_uri=tracking_uri,
            client=mlflow_client,
        )

    artifact_dir = (
        os.path.dirname(meta["artifact_uri"])
        if meta["artifact_uri"].endswith(".joblib")
        else meta["artifact_uri"]
    )
    primary_alias = _sanitize_label(meta["alias"])
    version_aliases = (
        ["champion", "default"]
        if primary_alias == "champion"
        else [primary_alias, f"mlflow-v{_sanitize_label(meta['mlflow_version'])}"]
    )
    labels = {
        "mlflow_run_id": _sanitize_label(meta["run_id"] or "none"),
        "mlflow_version": _sanitize_label(meta["mlflow_version"]),
        "mirrored_by": "mlflow-registry-bridge",
    }

    if dry_run or not project_id or project_id == "YOUR_PROJECT_ID":
        return {
            "status": "DRY_RUN_MIRRORED",
            "vertex_model_resource_name": (
                f"projects/{project_id}/locations/{region}/models/{mlflow_model_name}"
            ),
            "vertex_version_aliases": version_aliases,
            "artifact_uri": artifact_dir,
            "serving_image_uri": serving_image_uri,
            "labels": labels,
            "mlflow_metadata": meta,
        }

    from google.cloud import aiplatform

    aiplatform.init(project=project_id, location=region)
    existing = aiplatform.Model.list(filter=f'display_name="{mlflow_model_name}"')
    parent_model = existing[0].resource_name if existing else None

    uploaded = aiplatform.Model.upload(
        display_name=mlflow_model_name,
        parent_model=parent_model,
        artifact_uri=artifact_dir,
        serving_container_image_uri=serving_image_uri,
        serving_container_predict_route="/predict",
        serving_container_health_route="/health",
        serving_container_ports=[8080],
        version_aliases=version_aliases,
        version_description=(
            f"Mirrored from MLflow {mlflow_model_name} v{meta['mlflow_version']} "
            f"(run_id={meta['run_id']})"
        ),
        labels=labels,
        sync=True,
    )
    return {
        "status": "MIRRORED",
        "vertex_model_resource_name": uploaded.resource_name,
        "vertex_version_id": str(uploaded.version_id),
        "vertex_version_aliases": version_aliases,
        "artifact_uri": artifact_dir,
        "serving_image_uri": serving_image_uri,
        "labels": labels,
        "mlflow_metadata": meta,
    }


app = FastAPI(title="MLflow -> Vertex AI Model Registry Bridge", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "service": "mlflow-registry-bridge"}


@app.post("/webhook/mlflow-registry")
def handle_mlflow_webhook(payload: MlflowRegistryWebhookEvent) -> dict[str, Any]:
    if payload.event not in SUPPORTED_WEBHOOK_EVENTS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported MLflow event '{payload.event}'. Supported: {sorted(SUPPORTED_WEBHOOK_EVENTS)}",
        )
    defaults = _load_defaults()
    project_id = os.environ.get("GOOGLE_CLOUD_PROJECT", defaults["project_id"])
    region = os.environ.get("GOOGLE_CLOUD_LOCATION", defaults["region"])
    ar_repo = defaults["ar_docker_repo"]
    serving_image = os.environ.get(
        "SERVING_IMAGE_URI",
        f"{region}-docker.pkg.dev/{project_id}/{ar_repo}/mlops-serving:latest",
    )
    dry_run = os.environ.get("DRY_RUN", "false").lower() == "true"

    return sync_mlflow_version_to_vertex(
        mlflow_model_name=payload.model_name,
        project_id=project_id,
        region=region,
        serving_image_uri=serving_image,
        version=payload.version,
        alias=payload.alias,
        artifact_uri_override=payload.source,
        run_id_override=payload.run_id,
        metrics_override=payload.metrics,
        dry_run=dry_run,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Mirror an MLflow Model Registry version into Vertex AI Model Registry."
    )
    parser.add_argument("--mlflow-model-name", default="housing-price-predictor")
    parser.add_argument("--version", default="", help="Explicit MLflow model version number.")
    parser.add_argument("--alias", default="champion", help="MLflow alias to resolve (e.g. champion).")
    parser.add_argument("--artifact-uri", default="", help="Optional GCS artifact URI override.")
    parser.add_argument("--run-id", default="", help="Optional MLflow run_id override.")
    parser.add_argument("--config", default="configs/defaults.yaml")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    defaults = _load_defaults(REPO_ROOT / args.config)
    project_id = defaults["project_id"]
    region = defaults["region"]
    serving_image = (
        f"{region}-docker.pkg.dev/{project_id}/{defaults['ar_docker_repo']}/mlops-serving:latest"
    )

    result = sync_mlflow_version_to_vertex(
        mlflow_model_name=args.mlflow_model_name,
        project_id=project_id,
        region=region,
        serving_image_uri=serving_image,
        version=args.version,
        alias=args.alias,
        artifact_uri_override=args.artifact_uri,
        run_id_override=args.run_id,
        tracking_uri=defaults.get("mlflow_tracking_uri", ""),
        dry_run=args.dry_run,
    )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Step 5 — Vertex AI Model Registry versioning with @champion / @challenger aliases."""

import os
import re
from typing import Any, NamedTuple

from kfp.dsl import Input, Model

from components import DEFAULT_COMPONENT_BASE_IMAGE, kfp_component


def _sanitize_label(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9_-]", "-", value.lower())
    return cleaned[:63].strip("-") or "unknown"


def run_register_model(
    model_uri: str,
    model_display_name: str,
    serving_image_uri: str,
    project_id: str,
    region: str,
    rmse: float,
    r2: float,
    git_sha: str = "manual",
    dry_run: bool = False,
) -> dict[str, Any]:
    """Upload a versioned model under a single parent_model in Vertex AI Model Registry."""
    short_sha = _sanitize_label(git_sha[:7] if git_sha else "manual")
    artifact_dir = os.path.dirname(model_uri) if model_uri.endswith(".joblib") else model_uri

    if dry_run:
        return {
            "model_resource_name": (
                f"projects/{project_id}/locations/{region}/models/{model_display_name}"
            ),
            "model_version_id": "1",
            "version_alias": "champion",
            "is_first_version": True,
            "artifact_uri": artifact_dir,
            "serving_image_uri": serving_image_uri,
        }

    from google.cloud import aiplatform

    aiplatform.init(project=project_id, location=region)
    existing_models = aiplatform.Model.list(
        filter=f'display_name="{model_display_name}"'
    )

    if not existing_models:
        parent_model = None
        version_aliases = ["champion", "default"]
        primary_alias = "champion"
        is_first_version = True
    else:
        parent_model = existing_models[0].resource_name
        version_aliases = ["challenger", f"sha-{short_sha}"]
        primary_alias = "challenger"
        is_first_version = False

    labels = {
        "eval_rmse_int": str(max(0, int(round(rmse * 100)))),
        "eval_r2_bps": str(max(0, int(round(r2 * 10000)))),
        "git_sha": short_sha,
    }

    uploaded = aiplatform.Model.upload(
        display_name=model_display_name,
        parent_model=parent_model,
        artifact_uri=artifact_dir,
        serving_container_image_uri=serving_image_uri,
        serving_container_predict_route="/predict",
        serving_container_health_route="/health",
        serving_container_ports=[8080],
        version_aliases=version_aliases,
        version_description=(
            f"RMSE={rmse:.2f}, R2={r2:.4f}, git_sha={short_sha}, alias={primary_alias}"
        ),
        labels=labels,
        sync=True,
    )

    return {
        "model_resource_name": uploaded.resource_name,
        "model_version_id": str(uploaded.version_id),
        "version_alias": primary_alias,
        "is_first_version": is_first_version,
        "artifact_uri": artifact_dir,
        "serving_image_uri": serving_image_uri,
    }


@kfp_component(base_image=DEFAULT_COMPONENT_BASE_IMAGE)
def register_model_op(
    model_artifact: Input[Model],
    model_display_name: str,
    serving_image_uri: str,
    project_id: str,
    region: str,
    rmse: float,
    r2: float,
    git_sha: str = "manual",
) -> NamedTuple(
    "RegisterOutputs",
    [
        ("model_resource_name", str),
        ("model_version_id", str),
        ("version_alias", str),
        ("is_first_version", bool),
    ],
):
    from collections import namedtuple

    from components.register_model import run_register_model

    result = run_register_model(
        model_uri=model_artifact.uri,
        model_display_name=model_display_name,
        serving_image_uri=serving_image_uri,
        project_id=project_id,
        region=region,
        rmse=rmse,
        r2=r2,
        git_sha=git_sha,
    )

    Outputs = namedtuple(
        "RegisterOutputs",
        [
            "model_resource_name",
            "model_version_id",
            "version_alias",
            "is_first_version",
        ],
    )
    return Outputs(
        model_resource_name=result["model_resource_name"],
        model_version_id=result["model_version_id"],
        version_alias=result["version_alias"],
        is_first_version=result["is_first_version"],
    )

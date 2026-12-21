"""Step 6 — Canary Vertex AI Endpoint deployment with BigQuery request-response logging."""

import logging
from typing import Any, NamedTuple

from components import DEFAULT_COMPONENT_BASE_IMAGE, kfp_component

logger = logging.getLogger(__name__)


def compute_canary_traffic_split(
    existing_traffic_split: dict[str, int],
    canary_traffic_pct: int,
) -> dict[str, int]:
    """Compute a 100%-summing traffic split assigning canary_traffic_pct to new model '0'."""
    active = {k: int(v) for k, v in existing_traffic_split.items() if int(v) > 0}
    if not active:
        return {"0": 100}

    canary_pct = max(1, min(99, int(canary_traffic_pct)))
    remaining = 100 - canary_pct
    total_existing = sum(active.values())

    split: dict[str, int] = {"0": canary_pct}
    allocated = 0
    items = list(active.items())
    for idx, (model_id, weight) in enumerate(items):
        if idx == len(items) - 1:
            share = max(0, remaining - allocated)
        else:
            share = int(round(remaining * (weight / total_existing)))
            allocated += share
        if share > 0:
            split[model_id] = share

    return split


def _enable_bq_logging(
    project_id: str,
    region: str,
    endpoint_resource_name: str,
    bq_logging_uri: str,
    sampling_rate: float = 1.0,
) -> None:
    if not bq_logging_uri:
        return
    try:
        from google.cloud.aiplatform_v1 import (
            BigQueryDestination,
            Endpoint,
            EndpointServiceClient,
            PredictRequestResponseLoggingConfig,
        )
        from google.protobuf import field_mask_pb2

        client = EndpointServiceClient(
            client_options={"api_endpoint": f"{region}-aiplatform.googleapis.com"}
        )
        endpoint_proto = Endpoint(
            name=endpoint_resource_name,
            predict_request_response_logging_config=PredictRequestResponseLoggingConfig(
                enabled=True,
                sampling_rate=sampling_rate,
                bigquery_destination=BigQueryDestination(output_uri=bq_logging_uri),
            ),
        )
        update_mask = field_mask_pb2.FieldMask(
            paths=["predict_request_response_logging_config"]
        )
        client.update_endpoint(endpoint=endpoint_proto, update_mask=update_mask)
        logger.info("Enabled BigQuery request-response logging to %s", bq_logging_uri)
    except Exception as exc:
        logger.warning("Could not update BigQuery logging config: %s", exc)


def run_deploy_canary(
    project_id: str,
    region: str,
    endpoint_display_name: str,
    model_resource_name: str,
    model_version_id: str,
    is_first_version: bool,
    bq_logging_uri: str,
    canary_traffic_pct: int = 10,
    machine_type: str = "n1-standard-2",
    min_replica_count: int = 1,
    max_replica_count: int = 2,
    skip_endpoint_wait: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Find/create Vertex Endpoint and deploy v1 (100%) or challenger canary (90/10)."""
    if dry_run:
        split = {"0": 100} if is_first_version else {"champion-deployed": 90, "0": canary_traffic_pct}
        return {
            "endpoint_resource_name": (
                f"projects/{project_id}/locations/{region}/endpoints/{endpoint_display_name}"
            ),
            "deployed_model_id": f"dry-run-v{model_version_id}",
            "traffic_split": split,
            "bq_logging_uri": bq_logging_uri,
        }

    from google.cloud import aiplatform

    aiplatform.init(project=project_id, location=region)
    endpoints = aiplatform.Endpoint.list(
        filter=f'display_name="{endpoint_display_name}"'
    )
    if endpoints:
        endpoint = endpoints[0]
    else:
        endpoint = aiplatform.Endpoint.create(
            display_name=endpoint_display_name,
            sync=True,
        )

    _enable_bq_logging(
        project_id=project_id,
        region=region,
        endpoint_resource_name=endpoint.resource_name,
        bq_logging_uri=bq_logging_uri,
    )

    versioned_name = (
        f"{model_resource_name}@{model_version_id}"
        if "@" not in model_resource_name and model_version_id
        else model_resource_name
    )
    model = aiplatform.Model(versioned_name)

    existing_split = dict(endpoint.traffic_split or {})
    if is_first_version or not existing_split:
        traffic_split = {"0": 100}
    else:
        traffic_split = compute_canary_traffic_split(
            existing_traffic_split=existing_split,
            canary_traffic_pct=canary_traffic_pct,
        )

    deployed_display = f"{endpoint_display_name}-v{model_version_id}"
    endpoint.deploy(
        model=model,
        deployed_model_display_name=deployed_display,
        machine_type=machine_type,
        min_replica_count=min_replica_count,
        max_replica_count=max_replica_count,
        traffic_split=traffic_split,
        sync=not skip_endpoint_wait,
    )

    deployed_model_id = "pending"
    if not skip_endpoint_wait:
        refreshed = aiplatform.Endpoint(endpoint.resource_name)
        for dm in refreshed.gca_resource.deployed_models:
            if dm.display_name == deployed_display:
                deployed_model_id = dm.id
                break
        traffic_split = dict(refreshed.traffic_split or traffic_split)

    return {
        "endpoint_resource_name": endpoint.resource_name,
        "deployed_model_id": deployed_model_id,
        "traffic_split": traffic_split,
        "bq_logging_uri": bq_logging_uri,
    }


@kfp_component(base_image=DEFAULT_COMPONENT_BASE_IMAGE)
def deploy_canary_op(
    project_id: str,
    region: str,
    endpoint_display_name: str,
    model_resource_name: str,
    model_version_id: str,
    is_first_version: bool,
    bq_logging_uri: str,
    canary_traffic_pct: int = 10,
    machine_type: str = "n1-standard-2",
    min_replica_count: int = 1,
    max_replica_count: int = 2,
    skip_endpoint_wait: bool = False,
) -> NamedTuple(
    "DeployOutputs",
    [
        ("endpoint_resource_name", str),
        ("deployed_model_id", str),
        ("traffic_split_json", str),
    ],
):
    import json
    from collections import namedtuple

    from components.deploy_canary import run_deploy_canary

    if skip_endpoint_wait:
        from google.cloud import aiplatform

        aiplatform.init(project=project_id, location=region)
        eps = aiplatform.Endpoint.list(filter=f'display_name="{endpoint_display_name}"')
        if eps and len(eps[0].gca_resource.deployed_models) >= 2:
            ep = eps[0]
            split = dict(ep.traffic_split or {})
            dm_id = ep.gca_resource.deployed_models[0].id
            Outputs = namedtuple(
                "DeployOutputs",
                ["endpoint_resource_name", "deployed_model_id", "traffic_split_json"],
            )
            return Outputs(
                endpoint_resource_name=ep.resource_name,
                deployed_model_id=dm_id,
                traffic_split_json=json.dumps(split),
            )

    result = run_deploy_canary(
        project_id=project_id,
        region=region,
        endpoint_display_name=endpoint_display_name,
        model_resource_name=model_resource_name,
        model_version_id=model_version_id,
        is_first_version=is_first_version,
        bq_logging_uri=bq_logging_uri,
        canary_traffic_pct=canary_traffic_pct,
        machine_type=machine_type,
        min_replica_count=min_replica_count,
        max_replica_count=max_replica_count,
        skip_endpoint_wait=skip_endpoint_wait,
    )

    Outputs = namedtuple(
        "DeployOutputs",
        ["endpoint_resource_name", "deployed_model_id", "traffic_split_json"],
    )
    return Outputs(
        endpoint_resource_name=result["endpoint_resource_name"],
        deployed_model_id=result["deployed_model_id"],
        traffic_split_json=json.dumps(result["traffic_split"]),
    )

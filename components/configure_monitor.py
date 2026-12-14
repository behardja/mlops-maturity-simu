"""Step 7 — Vertex AI Model Monitoring v2 configuration component."""

import json
import logging
from datetime import datetime, timezone
from typing import Any, NamedTuple

from components import DEFAULT_COMPONENT_BASE_IMAGE, kfp_component

logger = logging.getLogger(__name__)


def build_monitor_spec(
    project_id: str,
    region: str,
    model_display_name: str,
    model_resource_name: str,
    model_version_id: str,
    endpoint_resource_name: str,
    baseline_bq_uri: str,
    prediction_logs_bq_uri: str,
    drift_threshold: float = 0.1,
    skew_threshold: float = 0.1,
    notification_email: str = "",
    pubsub_topic: str = "",
) -> dict[str, Any]:
    """Construct a declarative Vertex AI Model Monitoring v2 configuration payload."""
    return {
        "display_name": f"{model_display_name}-monitor-v2",
        "project_id": project_id,
        "region": region,
        "model_resource_name": model_resource_name,
        "model_version_id": model_version_id,
        "endpoint_resource_name": endpoint_resource_name,
        "training_dataset": {
            "bigquery_uri": baseline_bq_uri,
        },
        "target_dataset": {
            "bigquery_uri": prediction_logs_bq_uri,
        },
        "tabular_objective": {
            "feature_drift_spec": {
                "default_categorical_alert_threshold": drift_threshold,
                "default_numeric_alert_threshold": drift_threshold,
            },
            "feature_skew_spec": {
                "default_categorical_alert_threshold": skew_threshold,
                "default_numeric_alert_threshold": skew_threshold,
            },
        },
        "notifications": {
            "email": notification_email,
            "pubsub_topic": pubsub_topic,
        },
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def run_configure_monitor(
    project_id: str,
    region: str,
    model_display_name: str,
    model_resource_name: str,
    model_version_id: str,
    endpoint_resource_name: str,
    baseline_bq_uri: str,
    prediction_logs_bq_uri: str,
    drift_threshold: float = 0.1,
    skew_threshold: float = 0.1,
    notification_email: str = "",
    pubsub_topic: str = "",
    staging_bucket: str = "",
    dry_run: bool = False,
) -> dict[str, Any]:
    """Create/update Vertex AI Model Monitoring v2 or persist declarative monitor spec."""
    spec = build_monitor_spec(
        project_id=project_id,
        region=region,
        model_display_name=model_display_name,
        model_resource_name=model_resource_name,
        model_version_id=model_version_id,
        endpoint_resource_name=endpoint_resource_name,
        baseline_bq_uri=baseline_bq_uri,
        prediction_logs_bq_uri=prediction_logs_bq_uri,
        drift_threshold=drift_threshold,
        skew_threshold=skew_threshold,
        notification_email=notification_email,
        pubsub_topic=pubsub_topic,
    )

    if dry_run:
        return {
            "monitor_resource_name": (
                f"projects/{project_id}/locations/{region}/modelMonitors/{model_display_name}-monitor-v2"
            ),
            "monitor_status": "DRY_RUN_CONFIGURED",
            "baseline_bq_uri": baseline_bq_uri,
            "prediction_logs_bq_uri": prediction_logs_bq_uri,
            "spec": spec,
        }

    monitor_resource_name = ""
    monitor_status = "CONFIGURED_METADATA"

    try:
        import vertexai
        from vertexai.resources.preview import ml_monitoring

        vertexai.init(project=project_id, location=region)
        display_name = f"{model_display_name}-monitor-v2"
        existing = [
            m for m in ml_monitoring.ModelMonitor.list() if m.display_name == display_name
        ]
        if existing:
            monitor_resource_name = existing[0].resource_name
            monitor_status = "ACTIVE_V2_REUSED"
        else:
            from pathlib import Path

            import yaml

            schema_obj = None
            for candidate in (
                Path("models") / model_display_name / "monitoring" / "schema.yaml",
                Path("/app/models") / model_display_name / "monitoring" / "schema.yaml",
            ):
                if candidate.exists():
                    with open(candidate, encoding="utf-8") as fh:
                        raw_schema = yaml.safe_load(fh) or {}
                    feature_fields = [
                        ml_monitoring.spec.FieldSchema(
                            name=f["name"], data_type=f["data_type"]
                        )
                        for f in raw_schema.get("feature_fields", [])
                    ]
                    target_spec = raw_schema.get("target_field")
                    gt_fields = (
                        [
                            ml_monitoring.spec.FieldSchema(
                                name=target_spec["name"],
                                data_type=target_spec["data_type"],
                            )
                        ]
                        if target_spec
                        else None
                    )
                    pred_fields = [
                        ml_monitoring.spec.FieldSchema(
                            name=p["name"], data_type=p["data_type"]
                        )
                        for p in raw_schema.get("prediction_fields", [])
                    ] or None
                    if feature_fields:
                        schema_obj = ml_monitoring.spec.ModelMonitoringSchema(
                            feature_fields=feature_fields,
                            ground_truth_fields=gt_fields,
                            prediction_fields=pred_fields,
                        )
                    break

            out_spec = (
                ml_monitoring.spec.OutputSpec(
                    gcs_base_dir=f"{staging_bucket.rstrip('/')}/monitoring/{model_display_name}/outputs"
                )
                if staging_bucket
                else None
            )
            monitor = ml_monitoring.ModelMonitor.create(
                display_name=display_name,
                model_name=model_resource_name,
                model_version_id=str(model_version_id),
                model_monitoring_schema=schema_obj,
                training_dataset=ml_monitoring.spec.MonitoringInput(
                    table_uri=baseline_bq_uri
                ),
                tabular_objective_spec=ml_monitoring.spec.TabularObjective(
                    feature_drift_spec=ml_monitoring.spec.DataDriftSpec(
                        categorical_metric_type="l_infinity",
                        numeric_metric_type="jensen_shannon_divergence",
                        default_categorical_alert_threshold=drift_threshold,
                        default_numeric_alert_threshold=drift_threshold,
                    ),
                    prediction_output_drift_spec=ml_monitoring.spec.DataDriftSpec(
                        categorical_metric_type="l_infinity",
                        numeric_metric_type="jensen_shannon_divergence",
                        default_categorical_alert_threshold=skew_threshold,
                        default_numeric_alert_threshold=skew_threshold,
                    ),
                ),
                output_spec=out_spec,
            )
            monitor_resource_name = monitor.resource_name
            monitor_status = "ACTIVE_V2_CREATED"
    except Exception as exc:
        logger.warning(
            "Model Monitoring v2 preview API unavailable (%s); persisting declarative config.",
            exc,
        )
        monitor_resource_name = (
            f"projects/{project_id}/locations/{region}/modelMonitors/{model_display_name}-monitor-v2"
        )

    if staging_bucket:
        try:
            from google.cloud import storage

            bucket_name = staging_bucket.removeprefix("gs://").split("/")[0]
            client = storage.Client(project=project_id)
            blob_path = f"monitoring/{model_display_name}/monitor_v2_config.json"
            client.bucket(bucket_name).blob(blob_path).upload_from_string(
                json.dumps(spec, indent=2),
                content_type="application/json",
            )
        except Exception as exc:
            logger.warning("Could not write monitor metadata to GCS: %s", exc)

    return {
        "monitor_resource_name": monitor_resource_name,
        "monitor_status": monitor_status,
        "baseline_bq_uri": baseline_bq_uri,
        "prediction_logs_bq_uri": prediction_logs_bq_uri,
        "spec": spec,
    }


@kfp_component(base_image=DEFAULT_COMPONENT_BASE_IMAGE)
def configure_monitor_op(
    project_id: str,
    region: str,
    model_display_name: str,
    model_resource_name: str,
    model_version_id: str,
    endpoint_resource_name: str,
    baseline_bq_uri: str,
    prediction_logs_bq_uri: str,
    drift_threshold: float = 0.1,
    skew_threshold: float = 0.1,
    notification_email: str = "",
    pubsub_topic: str = "",
    staging_bucket: str = "",
) -> NamedTuple(
    "MonitorOutputs",
    [
        ("monitor_resource_name", str),
        ("monitor_status", str),
        ("baseline_bq_uri", str),
        ("prediction_logs_bq_uri", str),
    ],
):
    from collections import namedtuple

    from components.configure_monitor import run_configure_monitor

    result = run_configure_monitor(
        project_id=project_id,
        region=region,
        model_display_name=model_display_name,
        model_resource_name=model_resource_name,
        model_version_id=model_version_id,
        endpoint_resource_name=endpoint_resource_name,
        baseline_bq_uri=baseline_bq_uri,
        prediction_logs_bq_uri=prediction_logs_bq_uri,
        drift_threshold=drift_threshold,
        skew_threshold=skew_threshold,
        notification_email=notification_email,
        pubsub_topic=pubsub_topic,
        staging_bucket=staging_bucket,
    )

    Outputs = namedtuple(
        "MonitorOutputs",
        [
            "monitor_resource_name",
            "monitor_status",
            "baseline_bq_uri",
            "prediction_logs_bq_uri",
        ],
    )
    return Outputs(
        monitor_resource_name=result["monitor_resource_name"],
        monitor_status=result["monitor_status"],
        baseline_bq_uri=result["baseline_bq_uri"],
        prediction_logs_bq_uri=result["prediction_logs_bq_uri"],
    )

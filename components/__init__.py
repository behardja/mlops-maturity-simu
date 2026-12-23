"""Shared KFP v2 component package for Vertex AI MLOps training pipelines."""

import logging
import os
from collections.abc import Callable
from typing import Any

logger = logging.getLogger(__name__)

_PROJECT = (
    os.environ.get("GCP_PROJECT_ID")
    or os.environ.get("GOOGLE_CLOUD_PROJECT")
    or "YOUR_PROJECT_ID"
)
_REGION = (
    os.environ.get("GCP_REGION")
    or os.environ.get("GOOGLE_CLOUD_LOCATION")
    or "us-central1"
)

DEFAULT_COMPONENT_BASE_IMAGE = os.environ.get(
    "COMPONENT_BASE_IMAGE",
    f"{_REGION}-docker.pkg.dev/{_PROJECT}/mlops-containers/mlops-components:latest",
)

DEFAULT_MLFLOW_TRACKING_URI = os.environ.get(
    "MLFLOW_TRACKING_URI",
    "https://mlflow-tracking-YOUR_PROJECT_HASH-uc.a.run.app",
)

DEFAULT_SPARK_SCRIPT_URI = os.environ.get(
    "SPARK_SCRIPT_URI",
    f"gs://{_PROJECT}-mlops-demo/spark/housing_pyspark_prep.py",
)


def kfp_component(**kwargs: Any) -> Callable[[Any], Any]:
    """Apply kfp.dsl.component at compile time; no-op under _KFP_RUNTIME=true."""
    from kfp import dsl

    if hasattr(dsl, "component"):
        kwargs.setdefault("install_kfp_package", False)
        return dsl.component(**kwargs)
    return lambda fn: fn


def _ensure_mlflow_token(tracking_uri: str) -> None:
    """Populate MLFLOW_TRACKING_TOKEN with a Google OIDC ID token for Cloud Run IAM."""
    if os.environ.get("MLFLOW_TRACKING_TOKEN") or not tracking_uri.startswith("https://"):
        return
    try:
        from google.auth.transport.requests import Request
        from google.oauth2 import id_token

        token = id_token.fetch_id_token(Request(), tracking_uri)
        if token:
            os.environ["MLFLOW_TRACKING_TOKEN"] = token
            return
    except Exception:
        pass
    try:
        import subprocess

        token = subprocess.check_output(
            ["gcloud", "auth", "print-identity-token"],
            text=True,
            timeout=5,
        ).strip()
        if token:
            os.environ["MLFLOW_TRACKING_TOKEN"] = token
    except Exception:
        pass


def log_to_mlflow(
    experiment_name: str,
    run_name: str,
    params: dict[str, Any] | None = None,
    metrics: dict[str, float] | None = None,
    tags: dict[str, str] | None = None,
    tracking_uri: str = "",
) -> None:
    """Dual-log run parameters and metrics to the Cloud Run MLflow Tracking Server."""
    uri = tracking_uri or DEFAULT_MLFLOW_TRACKING_URI
    if not (uri and experiment_name and run_name):
        return
    try:
        import mlflow
        from mlflow.tracking import MlflowClient

        _ensure_mlflow_token(uri)
        mlflow.set_tracking_uri(uri)
        client = MlflowClient(tracking_uri=uri)

        exp = client.get_experiment_by_name(experiment_name)
        exp_id = exp.experiment_id if exp else client.create_experiment(experiment_name)

        runs = client.search_runs(
            experiment_ids=[exp_id],
            filter_string=f"tags.mlflow.runName = '{run_name}'",
            max_results=1,
        )
        if runs:
            run_id = runs[0].info.run_id
        else:
            run = client.create_run(
                experiment_id=exp_id,
                run_name=run_name,
                tags=tags or {},
            )
            run_id = run.info.run_id

        if tags:
            for k, v in tags.items():
                client.set_tag(run_id, str(k), str(v))
        if params:
            for k, v in params.items():
                try:
                    client.log_param(run_id, str(k), str(v))
                except Exception:
                    pass
        if metrics:
            for k, v in metrics.items():
                client.log_metric(run_id, str(k), float(v))
    except Exception as exc:
        logger.warning("MLflow dual-logging skipped (%s): %s", uri, exc)

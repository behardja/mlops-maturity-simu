"""Submit the 7-step Vertex AI KFP v2 PipelineJob for any model under models/<name>/."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


from deployment import load_yaml_with_env  # noqa: E402


def _load_yaml(path: Path, project_id: str = "", region: str = "") -> dict[str, Any]:
    return load_yaml_with_env(path, project_id=project_id, region=region)


def _detect_git_sha() -> str:
    env_sha = os.environ.get("GITHUB_SHA")
    if env_sha:
        return env_sha[:12]
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=REPO_ROOT,
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        return out or "manual"
    except Exception:
        return "manual"


def build_pipeline_parameters(
    defaults: dict[str, Any],
    model_cfg: dict[str, Any],
    git_sha: str,
    run_name: str,
    serving_image_uri: str = "",
    max_rmse_override: float | None = None,
    fast_deploy: bool = False,
    use_local_data: bool = False,
) -> dict[str, Any]:
    """Build strongly typed KFP v2 parameter_values from defaults.yaml + model.yaml."""
    project_id = defaults["project_id"]
    region = defaults["region"]
    ar_docker = defaults["ar_docker_repo"]
    resolved_serving = (
        serving_image_uri
        or f"{region}-docker.pkg.dev/{project_id}/{ar_docker}/mlops-serving:latest"
    )
    hyper = model_cfg["training"]["hyperparameters"]
    data_cfg = model_cfg["data"]
    eval_cfg = model_cfg["evaluation"]
    serving_cfg = model_cfg["serving"]
    bq_cfg = model_cfg["bigquery"]
    mon_cfg = model_cfg["monitoring"]

    return {
        "project_id": project_id,
        "region": region,
        "model_display_name": model_cfg["name"],
        "endpoint_display_name": serving_cfg["endpoint_display_name"],
        "source_uri": data_cfg["local_path"] if use_local_data else data_cfg["gcs_uri"],
        "serving_image_uri": resolved_serving,
        "numeric_features_json": json.dumps(data_cfg["numeric_features"]),
        "categorical_features_json": json.dumps(data_cfg["categorical_features"]),
        "target_column": data_cfg["target_column"],
        "bq_dataset": defaults["bq_dataset"],
        "baseline_table": bq_cfg["baseline_table"],
        "prediction_logs_table": bq_cfg["prediction_logs_table"],
        "experiment_name": model_cfg["experiment_name"],
        "staging_bucket": defaults["staging_bucket"],
        "retrain_topic": mon_cfg["retrain_topic"],
        "test_size": float(model_cfg["training"].get("test_size", 0.2)),
        "random_state": int(model_cfg["training"].get("random_state", 42)),
        "max_iter": int(hyper["max_iter"]),
        "learning_rate": float(hyper["learning_rate"]),
        "max_depth": int(hyper["max_depth"]),
        "l2_regularization": float(hyper["l2_regularization"]),
        "max_rmse": float(
            max_rmse_override if max_rmse_override is not None else eval_cfg["max_rmse"]
        ),
        "min_r2": float(eval_cfg.get("min_r2", 0.80)),
        "canary_traffic_pct": int(serving_cfg.get("canary_traffic_pct", 10)),
        "machine_type": serving_cfg.get("machine_type", "n1-standard-2"),
        "min_replica_count": int(serving_cfg.get("min_replica_count", 1)),
        "max_replica_count": int(serving_cfg.get("max_replica_count", 2)),
        "drift_threshold": float(mon_cfg.get("drift_threshold", 0.1)),
        "skew_threshold": float(mon_cfg.get("skew_threshold", 0.1)),
        "git_sha": git_sha,
        "run_name": run_name,
        "skip_endpoint_wait": bool(fast_deploy),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Submit a Vertex AI KFP v2 PipelineJob.")
    parser.add_argument(
        "--model-dir",
        default="models/housing-price-predictor",
        help="Model folder containing model.yaml.",
    )
    parser.add_argument(
        "--config",
        default="configs/defaults.yaml",
        help="Project defaults YAML.",
    )
    parser.add_argument(
        "--project-id",
        default="",
        help="Optional GCP project ID override (falls back to GCP_PROJECT_ID / defaults.yaml).",
    )
    parser.add_argument(
        "--region",
        default="",
        help="Optional GCP region override (falls back to GCP_REGION / defaults.yaml).",
    )
    parser.add_argument(
        "--template-path",
        default="",
        help="Local compiled YAML or AR KFP URI (https://<region>-kfp.pkg.dev/...).",
    )
    parser.add_argument(
        "--serving-image",
        default="",
        help="Override serving container image URI.",
    )
    parser.add_argument(
        "--max-rmse",
        type=float,
        default=None,
        help="Override evaluation max_rmse threshold (useful to demo quality-gate rejection).",
    )
    parser.add_argument(
        "--git-sha",
        default="",
        help="Git SHA tag logged to Vertex AI Experiments & Model Registry.",
    )
    parser.add_argument(
        "--fast-deploy",
        action="store_true",
        help="Submit endpoint deployment asynchronously without blocking the pipeline step.",
    )
    parser.add_argument(
        "--use-local-data",
        action="store_true",
        help="Use sample CSV bundled inside the component container image instead of GCS URI.",
    )
    parser.add_argument(
        "--wait",
        action="store_true",
        help="Wait for the PipelineJob to complete.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print resolved PipelineJob parameters without submitting to Vertex AI.",
    )
    args = parser.parse_args(argv)

    defaults = _load_yaml(
        REPO_ROOT / args.config,
        project_id=args.project_id,
        region=args.region,
    )
    model_cfg = _load_yaml(
        REPO_ROOT / args.model_dir / "model.yaml",
        project_id=defaults["project_id"],
        region=defaults["region"],
    )

    git_sha = args.git_sha or _detect_git_sha()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    run_name = f"{model_cfg['name']}-{stamp}"

    params = build_pipeline_parameters(
        defaults=defaults,
        model_cfg=model_cfg,
        git_sha=git_sha,
        run_name=run_name,
        serving_image_uri=args.serving_image,
        max_rmse_override=args.max_rmse,
        fast_deploy=args.fast_deploy,
        use_local_data=args.use_local_data,
    )

    template_path = args.template_path
    if not template_path:
        template_path = (
            f"https://{defaults['region']}-kfp.pkg.dev/{defaults['project_id']}/"
            f"{defaults['ar_kfp_repo']}/vertex-mlops-training-pipeline/latest"
        )

    if args.dry_run:
        print(json.dumps({"template_path": template_path, "parameter_values": params}, indent=2))
        return 0

    from google.cloud import aiplatform

    aiplatform.init(
        project=defaults["project_id"],
        location=defaults["region"],
        staging_bucket=defaults["staging_bucket"],
    )

    job = aiplatform.PipelineJob(
        display_name=run_name,
        template_path=template_path,
        pipeline_root=defaults["pipeline_root"],
        parameter_values=params,
        enable_caching=True,
        labels={"model": model_cfg["name"], "git_sha": git_sha[:12].lower()},
    )
    job.submit(
        service_account=defaults["service_account"],
        experiment=model_cfg["experiment_name"],
    )

    project_id = defaults["project_id"]
    region = defaults["region"]
    print(f"Submitted PipelineJob: {job.resource_name}")
    print(f"Pipeline Console:   {job._dashboard_uri()}")
    print(
        f"Experiments UI:     https://console.cloud.google.com/vertex-ai/experiments/"
        f"locations/{region}/experiments/{model_cfg['experiment_name']}/runs?project={project_id}"
    )
    print(
        f"Model Registry UI:  https://console.cloud.google.com/vertex-ai/models?project={project_id}"
    )

    if args.wait:
        job.wait()
        print(f"PipelineJob finished with state: {job.state}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

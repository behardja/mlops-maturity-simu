"""Submit a Vertex AI BatchPredictionJob using the @champion model version."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


from deployment import load_yaml_with_env  # noqa: E402


def _load_yaml(path: Path) -> dict[str, Any]:
    return load_yaml_with_env(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run a Vertex AI BatchPredictionJob.")
    parser.add_argument("--model-dir", default="models/housing-price-predictor")
    parser.add_argument("--config", default="configs/defaults.yaml")
    parser.add_argument(
        "--bq-source",
        default="",
        help="BigQuery source URI (defaults to model's baseline table).",
    )
    parser.add_argument(
        "--gcs-source",
        default="",
        help="Optional GCS JSONL/CSV input URI instead of BigQuery.",
    )
    parser.add_argument("--machine-type", default="n1-standard-2")
    parser.add_argument("--sync", action="store_true", help="Wait for batch job completion.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    defaults = _load_yaml(REPO_ROOT / args.config)
    model_cfg = _load_yaml(REPO_ROOT / args.model_dir / "model.yaml")

    project_id = defaults["project_id"]
    region = defaults["region"]
    bq_dataset = defaults["bq_dataset"]
    bq_source = (
        args.bq_source
        or f"bq://{project_id}.{bq_dataset}.{model_cfg['bigquery']['baseline_table']}"
    )
    bq_dest = f"bq://{project_id}.{bq_dataset}"
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    job_name = f"{model_cfg['name']}-batch-{stamp}"

    spec = {
        "job_display_name": job_name,
        "model_display_name": model_cfg["name"],
        "version_alias": "champion",
        "source": args.gcs_source or bq_source,
        "bigquery_destination_prefix": bq_dest,
        "machine_type": args.machine_type,
    }
    if args.dry_run:
        print(json.dumps(spec, indent=2))
        return 0

    from google.cloud import aiplatform

    aiplatform.init(project=project_id, location=region)
    models = aiplatform.Model.list(filter=f'display_name="{model_cfg["name"]}"')
    if not models:
        raise SystemExit(f"Model '{model_cfg['name']}' not found in Vertex AI Model Registry.")

    champion = aiplatform.Model(f"{models[0].resource_name}@champion")
    kwargs: dict[str, Any] = {
        "job_display_name": job_name,
        "machine_type": args.machine_type,
        "starting_replica_count": 1,
        "max_replica_count": 2,
        "bigquery_destination_prefix": bq_dest,
        "sync": args.sync,
    }
    if args.gcs_source:
        kwargs["gcs_source"] = args.gcs_source
        kwargs["instances_format"] = "jsonl" if args.gcs_source.endswith(".jsonl") else "csv"
    else:
        kwargs["bigquery_source"] = bq_source
        kwargs["instances_format"] = "bigquery"

    batch_job = champion.batch_predict(**kwargs)
    print(f"Submitted BatchPredictionJob: {batch_job.resource_name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

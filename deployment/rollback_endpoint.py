"""Instant rollback: restore 100% traffic to @champion and undeploy @challenger canary."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


from deployment import load_yaml_with_env  # noqa: E402


def _load_yaml(path: Path) -> dict[str, Any]:
    return load_yaml_with_env(path)


def rollback_endpoint(
    project_id: str,
    region: str,
    model_display_name: str,
    endpoint_display_name: str,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Shift 100% traffic back to @champion deployed model and undeploy non-champion versions."""
    if dry_run:
        return {
            "status": "DRY_RUN_ROLLED_BACK",
            "model_display_name": model_display_name,
            "endpoint_display_name": endpoint_display_name,
            "traffic_split": {"champion": 100},
        }

    from google.cloud import aiplatform

    aiplatform.init(project=project_id, location=region)
    models = aiplatform.Model.list(filter=f'display_name="{model_display_name}"')
    if not models:
        raise ValueError(f"Model '{model_display_name}' not found in Vertex AI Model Registry.")

    parent = models[0]
    registry = aiplatform.models.ModelRegistry(model=parent.resource_name)
    champion_version = registry.get_version_info("champion").version_id

    endpoints = aiplatform.Endpoint.list(
        filter=f'display_name="{endpoint_display_name}"'
    )
    if not endpoints:
        raise ValueError(f"Endpoint '{endpoint_display_name}' not found.")
    endpoint = endpoints[0]

    champion_deployed_id = None
    canary_ids: list[str] = []
    for dm in endpoint.gca_resource.deployed_models:
        if dm.model_version_id == champion_version:
            champion_deployed_id = dm.id
        else:
            canary_ids.append(dm.id)

    if not champion_deployed_id:
        raise ValueError(
            f"Champion version {champion_version} is not deployed on '{endpoint_display_name}'."
        )

    for canary_id in canary_ids:
        endpoint.undeploy(
            deployed_model_id=canary_id,
            traffic_split={champion_deployed_id: 100},
            sync=True,
        )

    return {
        "status": "ROLLED_BACK",
        "champion_version_id": champion_version,
        "endpoint_resource_name": endpoint.resource_name,
        "removed_deployed_models": canary_ids,
        "traffic_split": {champion_deployed_id: 100},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rollback Vertex AI Endpoint canary to @champion.")
    parser.add_argument("--model-dir", default="models/housing-price-predictor")
    parser.add_argument("--config", default="configs/defaults.yaml")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    defaults = _load_yaml(REPO_ROOT / args.config)
    model_cfg = _load_yaml(REPO_ROOT / args.model_dir / "model.yaml")

    result = rollback_endpoint(
        project_id=defaults["project_id"],
        region=defaults["region"],
        model_display_name=model_cfg["name"],
        endpoint_display_name=model_cfg["serving"]["endpoint_display_name"],
        dry_run=args.dry_run,
    )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

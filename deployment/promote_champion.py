"""Promote @challenger to @champion in Model Registry and shift endpoint traffic to 100%."""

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


def promote_challenger(
    project_id: str,
    region: str,
    model_display_name: str,
    endpoint_display_name: str,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Reassign @champion + default aliases to @challenger and route 100% traffic to it."""
    if dry_run:
        return {
            "status": "DRY_RUN",
            "model_display_name": model_display_name,
            "endpoint_display_name": endpoint_display_name,
            "new_champion_alias": "champion",
            "traffic_split": {"challenger": 100},
        }

    from google.cloud import aiplatform

    aiplatform.init(project=project_id, location=region)
    models = aiplatform.Model.list(filter=f'display_name="{model_display_name}"')
    if not models:
        raise ValueError(f"Model '{model_display_name}' not found in Vertex AI Model Registry.")

    parent = models[0]
    registry = aiplatform.models.ModelRegistry(model=parent.resource_name)
    challenger_info = registry.get_version_info("challenger")
    challenger_version = challenger_info.version_id

    registry.add_version_aliases(["champion", "default"], version=challenger_version)
    try:
        registry.remove_version_aliases(["challenger"], version=challenger_version)
    except Exception:
        pass

    endpoints = aiplatform.Endpoint.list(
        filter=f'display_name="{endpoint_display_name}"'
    )
    if not endpoints:
        raise ValueError(f"Endpoint '{endpoint_display_name}' not found.")
    endpoint = endpoints[0]

    target_deployed_id = None
    stale_deployed_ids: list[str] = []
    for dm in endpoint.gca_resource.deployed_models:
        if dm.model_version_id == challenger_version:
            target_deployed_id = dm.id
        else:
            stale_deployed_ids.append(dm.id)

    if not target_deployed_id:
        raise ValueError(
            f"Challenger version {challenger_version} is not currently deployed on "
            f"endpoint '{endpoint_display_name}'."
        )

    for stale_id in stale_deployed_ids:
        endpoint.undeploy(
            deployed_model_id=stale_id,
            traffic_split={target_deployed_id: 100},
            sync=True,
        )

    return {
        "status": "PROMOTED",
        "model_resource_name": parent.resource_name,
        "promoted_version_id": challenger_version,
        "endpoint_resource_name": endpoint.resource_name,
        "traffic_split": {target_deployed_id: 100},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Promote @challenger model to 100% @champion.")
    parser.add_argument("--model-dir", default="models/housing-price-predictor")
    parser.add_argument("--config", default="configs/defaults.yaml")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    defaults = _load_yaml(REPO_ROOT / args.config)
    model_cfg = _load_yaml(REPO_ROOT / args.model_dir / "model.yaml")

    result = promote_challenger(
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

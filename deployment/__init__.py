"""Operational CLIs and shared environment configuration helpers."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml


def resolve_env_project(explicit_project: str = "") -> str:
    return (
        explicit_project
        or os.environ.get("GCP_PROJECT_ID", "")
        or os.environ.get("GOOGLE_CLOUD_PROJECT", "")
    ).strip()


def resolve_env_region(explicit_region: str = "") -> str:
    return (
        explicit_region
        or os.environ.get("GCP_REGION", "")
        or os.environ.get("GOOGLE_CLOUD_LOCATION", "")
    ).strip()


def apply_env_overrides(
    data: Any,
    project_id: str = "",
    region: str = "",
) -> Any:
    """Recursively substitute YOUR_PROJECT_ID with active GCP_PROJECT_ID / GOOGLE_CLOUD_PROJECT."""
    resolved_project = resolve_env_project(project_id)
    resolved_region = resolve_env_region(region)

    def _walk(node: Any) -> Any:
        if isinstance(node, dict):
            out = {k: _walk(v) for k, v in node.items()}
            if (
                resolved_project
                and resolved_project != "YOUR_PROJECT_ID"
                and out.get("project_id") == "YOUR_PROJECT_ID"
            ):
                out["project_id"] = resolved_project
            if resolved_region and "region" in out and out.get("region"):
                out["region"] = resolved_region
            return out
        if isinstance(node, list):
            return [_walk(item) for item in node]
        if (
            isinstance(node, str)
            and resolved_project
            and resolved_project != "YOUR_PROJECT_ID"
        ):
            return node.replace("YOUR_PROJECT_ID", resolved_project)
        return node

    return _walk(data)


def load_yaml_with_env(
    path: Path,
    project_id: str = "",
    region: str = "",
) -> dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    return apply_env_overrides(raw, project_id=project_id, region=region)

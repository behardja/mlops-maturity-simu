"""Compile the KFP v2 training pipeline to YAML and optionally upload to Artifact Registry."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from kfp import compiler

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from deployment import load_yaml_with_env  # noqa: E402


def load_defaults(
    config_path: Path,
    project_id: str = "",
    region: str = "",
) -> dict:
    return load_yaml_with_env(config_path, project_id=project_id, region=region)


def compile_pipeline(
    output_path: Path,
    base_image: str | None = None,
) -> Path:
    """Compile training_pipeline to KFP v2 YAML at output_path."""
    if base_image:
        os.environ["COMPONENT_BASE_IMAGE"] = base_image

    from pipelines.training_pipeline import training_pipeline

    features_dir = REPO_ROOT / "components" / "features"
    discovered = (
        sorted(p.name for p in features_dir.glob("feature_eng_*.py"))
        if features_dir.is_dir()
        else []
    )
    if discovered:
        print(f"Discovered custom KFP v2 feature components: {', '.join(discovered)}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    compiler.Compiler().compile(
        pipeline_func=training_pipeline,
        package_path=str(output_path),
    )
    return output_path


def upload_to_artifact_registry(
    template_path: Path,
    project_id: str,
    region: str,
    ar_kfp_repo: str,
    tags: list[str],
    description: str = "Vertex AI MLOps Maturity 7-step training pipeline",
) -> tuple[str, str]:
    """Push compiled KFP v2 YAML template to Artifact Registry KFP repository."""
    from kfp.registry import RegistryClient

    host = f"https://{region}-kfp.pkg.dev/{project_id}/{ar_kfp_repo}"
    client = RegistryClient(host=host)
    package_name, version = client.upload_pipeline(
        file_name=str(template_path),
        tags=tags,
        extra_headers={"description": description},
    )
    template_uri = f"{host}/{package_name}/{tags[0]}"
    return template_uri, str(version)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compile and optionally upload KFP v2 pipeline.")
    parser.add_argument(
        "--output",
        default="build/training_pipeline.yaml",
        help="Destination path for compiled KFP v2 YAML.",
    )
    parser.add_argument(
        "--config",
        default="configs/defaults.yaml",
        help="Path to project defaults YAML.",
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
        "--base-image",
        default="",
        help="Override component base Docker image URI before compiling.",
    )
    parser.add_argument(
        "--upload",
        action="store_true",
        help="Upload compiled template to Artifact Registry KFP repo.",
    )
    parser.add_argument(
        "--tags",
        nargs="+",
        default=["latest"],
        help="Tags applied when uploading to Artifact Registry KFP repo.",
    )
    args = parser.parse_args(argv)

    cfg = load_defaults(
        REPO_ROOT / args.config,
        project_id=args.project_id,
        region=args.region,
    )
    os.environ["GCP_PROJECT_ID"] = str(cfg["project_id"])
    os.environ["GCP_REGION"] = str(cfg["region"])
    resolved_base_image = args.base_image or (
        f"{cfg['region']}-docker.pkg.dev/{cfg['project_id']}/"
        f"{cfg['ar_docker_repo']}/mlops-components:latest"
    )
    out_file = (
        Path(args.output) if Path(args.output).is_absolute() else REPO_ROOT / args.output
    )
    compiled = compile_pipeline(
        output_path=out_file,
        base_image=resolved_base_image,
    )
    print(f"Compiled KFP v2 pipeline spec: {compiled}")

    if args.upload:
        uri, version = upload_to_artifact_registry(
            template_path=compiled,
            project_id=cfg["project_id"],
            region=cfg["region"],
            ar_kfp_repo=cfg["ar_kfp_repo"],
            tags=args.tags,
        )
        print(f"Uploaded KFP template: {uri} (version={version})")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

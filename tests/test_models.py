"""Central model contract tests — auto-discovers every models/*/model.yaml."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
MODEL_DIRS = sorted(p.parent for p in (REPO_ROOT / "models").glob("*/model.yaml"))
MODEL_IDS = [d.name for d in MODEL_DIRS]


def _load_yaml(path: Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def test_at_least_two_models_discovered() -> None:
    assert "housing-price-predictor" in MODEL_IDS
    assert "retail-demand-forecast" in MODEL_IDS


def test_defaults_yaml_contract(defaults_cfg: dict[str, Any]) -> None:
    for key in (
        "project_id",
        "region",
        "staging_bucket",
        "ar_docker_repo",
        "ar_kfp_repo",
        "bq_dataset",
        "service_account",
        "cicd",
    ):
        assert key in defaults_cfg and defaults_cfg[key], f"configs/defaults.yaml missing {key}"
    assert isinstance(defaults_cfg["project_id"], str) and defaults_cfg["project_id"].strip()
    assert defaults_cfg["region"] == "us-central1"
    assert defaults_cfg["staging_bucket"].startswith("gs://")
    assert defaults_cfg["cicd"]["github_repo"].startswith("behardja/")


def test_env_override_replaces_your_project_id(monkeypatch: pytest.MonkeyPatch) -> None:
    from deployment import load_yaml_with_env

    monkeypatch.setenv("GCP_PROJECT_ID", "custom-gcp-proj-99")
    monkeypatch.setenv("GCP_REGION", "us-east4")
    resolved = load_yaml_with_env(REPO_ROOT / "configs" / "defaults.yaml")
    assert resolved["project_id"] == "custom-gcp-proj-99"
    assert resolved["region"] == "us-east4"
    assert resolved["staging_bucket"] == "gs://custom-gcp-proj-99-mlops-demo"
    assert "custom-gcp-proj-99" in resolved["service_account"]

    model_resolved = load_yaml_with_env(
        REPO_ROOT / "models" / "housing-price-predictor" / "model.yaml"
    )
    assert "gs://custom-gcp-proj-99-mlops-demo/" in model_resolved["data"]["gcs_uri"]


@pytest.mark.parametrize("model_dir", MODEL_DIRS, ids=MODEL_IDS)
def test_model_yaml_schema(model_dir: Path) -> None:
    cfg = _load_yaml(model_dir / "model.yaml")
    name = model_dir.name
    assert cfg["name"] == name
    assert len(f"{name}-sa") <= 30, f"{name}-sa exceeds GCP 30-char service account ID limit"

    for section in ("data", "training", "evaluation", "serving", "bigquery", "monitoring"):
        assert section in cfg, f"{name}/model.yaml missing section '{section}'"

    assert cfg["data"]["numeric_features"], f"{name}: numeric_features must be non-empty"
    assert cfg["data"]["target_column"], f"{name}: target_column unset"
    assert float(cfg["evaluation"]["max_rmse"]) > 0
    assert 0 < int(cfg["serving"]["canary_traffic_pct"]) < 100
    assert 0.0 < float(cfg["monitoring"]["drift_threshold"]) <= 1.0


@pytest.mark.parametrize("model_dir", MODEL_DIRS, ids=MODEL_IDS)
def test_sample_dataset_matches_model_schema(model_dir: Path) -> None:
    cfg = _load_yaml(model_dir / "model.yaml")
    csv_path = REPO_ROOT / cfg["data"]["local_path"]
    assert csv_path.exists(), f"Missing sample CSV: {csv_path}"

    df = pd.read_csv(csv_path)
    assert len(df) >= 200, f"{model_dir.name}: expected >=200 rows, got {len(df)}"

    expected_cols = {
        *cfg["data"]["numeric_features"],
        *cfg["data"]["categorical_features"],
        cfg["data"]["target_column"],
    }
    missing = expected_cols - set(df.columns)
    assert not missing, f"{model_dir.name}: sample CSV missing columns {sorted(missing)}"
    assert df[cfg["data"]["target_column"]].notna().all()


@pytest.mark.parametrize("model_dir", MODEL_DIRS, ids=MODEL_IDS)
def test_monitoring_specs_exist_and_align(model_dir: Path) -> None:
    cfg = _load_yaml(model_dir / "model.yaml")
    schema_path = model_dir / "monitoring" / "schema.yaml"
    alert_path = model_dir / "monitoring" / "alert.yaml"
    assert schema_path.exists(), f"{model_dir.name}: missing monitoring/schema.yaml"
    assert alert_path.exists(), f"{model_dir.name}: missing monitoring/alert.yaml"

    schema = _load_yaml(schema_path)
    alert = _load_yaml(alert_path)
    declared_features = {f["name"] for f in schema["feature_fields"]}
    expected_features = {
        *cfg["data"]["numeric_features"],
        *cfg["data"]["categorical_features"],
    }
    assert declared_features == expected_features
    assert schema["target_field"]["name"] == cfg["data"]["target_column"]
    assert cfg["monitoring"]["retrain_topic"] in alert["ct_trigger"]["pubsub_topic"]

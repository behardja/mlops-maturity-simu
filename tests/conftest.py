"""Shared pytest fixtures for offline MLOps unit, component, serving, and compile tests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from components.ingest_data import run_ingest_data
from components.train_model import run_train_model
from components.validate_split import run_validate_split

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture(scope="session")
def defaults_cfg() -> dict[str, Any]:
    with open(REPO_ROOT / "configs" / "defaults.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


@pytest.fixture(scope="session")
def housing_cfg() -> dict[str, Any]:
    with open(
        REPO_ROOT / "models" / "housing-price-predictor" / "model.yaml",
        encoding="utf-8",
    ) as fh:
        return yaml.safe_load(fh)


@pytest.fixture(scope="session")
def retail_cfg() -> dict[str, Any]:
    with open(
        REPO_ROOT / "models" / "retail-demand-forecast" / "model.yaml",
        encoding="utf-8",
    ) as fh:
        return yaml.safe_load(fh)


@pytest.fixture(scope="session")
def trained_housing_artifacts(
    tmp_path_factory: pytest.TempPathFactory,
    housing_cfg: dict[str, Any],
) -> dict[str, Any]:
    """Train the housing Pipeline once per test session for component + serving tests."""
    work_dir = tmp_path_factory.mktemp("housing_pipeline")
    raw_path = work_dir / "raw.parquet"
    train_path = work_dir / "train.parquet"
    test_path = work_dir / "test.parquet"
    model_dir = work_dir / "model_artifact"

    ingest_res = run_ingest_data(
        source_uri=str(REPO_ROOT / housing_cfg["data"]["local_path"]),
        output_dataset_path=str(raw_path),
    )
    split_res = run_validate_split(
        raw_dataset_path=str(raw_path),
        train_dataset_path=str(train_path),
        test_dataset_path=str(test_path),
        numeric_features=housing_cfg["data"]["numeric_features"],
        categorical_features=housing_cfg["data"]["categorical_features"],
        target_column=housing_cfg["data"]["target_column"],
        test_size=housing_cfg["training"]["test_size"],
        random_state=housing_cfg["training"]["random_state"],
    )
    hyper = housing_cfg["training"]["hyperparameters"]
    train_res = run_train_model(
        train_dataset_path=str(train_path),
        model_output_dir=str(model_dir),
        numeric_features=housing_cfg["data"]["numeric_features"],
        categorical_features=housing_cfg["data"]["categorical_features"],
        target_column=housing_cfg["data"]["target_column"],
        max_iter=hyper["max_iter"],
        learning_rate=hyper["learning_rate"],
        max_depth=hyper["max_depth"],
        l2_regularization=hyper["l2_regularization"],
        random_state=housing_cfg["training"]["random_state"],
    )
    return {
        "work_dir": work_dir,
        "raw_path": raw_path,
        "train_path": train_path,
        "test_path": test_path,
        "model_dir": model_dir,
        "ingest": ingest_res,
        "split": split_res,
        "train": train_res,
    }

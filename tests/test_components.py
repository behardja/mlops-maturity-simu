"""In-process tests for all 7 KFP v2 component implementations (no GCP creds needed)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import pandera.errors as pa_errors
import pytest

from components.configure_monitor import run_configure_monitor
from components.deploy_canary import compute_canary_traffic_split, run_deploy_canary
from components.evaluate_gate import run_evaluate_gate, run_log_rejection
from components.ingest_data import run_ingest_data
from components.register_model import run_register_model
from components.train_model import run_train_model
from components.validate_split import run_validate_split


def test_ingest_and_leak_free_split_housing(
    trained_housing_artifacts: dict[str, Any],
) -> None:
    assert trained_housing_artifacts["ingest"]["row_count"] == 250
    split = trained_housing_artifacts["split"]
    assert split["validation_status"] == "PASSED"
    assert split["train_rows"] == 200
    assert split["test_rows"] == 50

    train_df = pd.read_parquet(trained_housing_artifacts["train_path"])
    test_df = pd.read_parquet(trained_housing_artifacts["test_path"])
    # Verify raw missing LotFrontage values were NOT imputed before splitting (zero leakage).
    assert (train_df["LotFrontage"].isna().sum() + test_df["LotFrontage"].isna().sum()) > 0


def test_validate_split_rejects_invalid_target(
    tmp_path: Path, housing_cfg: dict[str, Any]
) -> None:
    bad_df = pd.DataFrame(
        [
            {
                "LotFrontage": 70.0,
                "LotArea": 8000,
                "OverallQual": 7,
                "YearBuilt": 2000,
                "GrLivArea": 1500,
                "GarageCars": 2,
                "SaleType": "WD",
                "Neighborhood": "CollgCr",
                "SalePrice": -5000.0,
            }
        ]
        * 10
    )
    raw_file = tmp_path / "bad.parquet"
    bad_df.to_parquet(raw_file, index=False)

    with pytest.raises(pa_errors.SchemaErrors):
        run_validate_split(
            raw_dataset_path=str(raw_file),
            train_dataset_path=str(tmp_path / "train.parquet"),
            test_dataset_path=str(tmp_path / "test.parquet"),
            numeric_features=housing_cfg["data"]["numeric_features"],
            categorical_features=housing_cfg["data"]["categorical_features"],
            target_column=housing_cfg["data"]["target_column"],
        )


def test_evaluate_gate_passes_and_generates_html_report(
    tmp_path: Path,
    housing_cfg: dict[str, Any],
    trained_housing_artifacts: dict[str, Any],
) -> None:
    report_path = tmp_path / "residual_report.html"
    eval_res = run_evaluate_gate(
        test_dataset_path=str(trained_housing_artifacts["test_path"]),
        model_dir=str(trained_housing_artifacts["model_dir"]),
        residual_report_path=str(report_path),
        target_column=housing_cfg["data"]["target_column"],
        max_rmse=housing_cfg["evaluation"]["max_rmse"],
        min_r2=housing_cfg["evaluation"]["min_r2"],
        model_display_name=housing_cfg["name"],
    )
    assert eval_res["promote"] == "true"
    assert eval_res["rmse"] < 35000.0
    assert eval_res["r2"] > 0.85
    assert report_path.exists()
    html_text = report_path.read_text(encoding="utf-8")
    assert "PROMOTE" in html_text
    assert "<svg" in html_text


def test_evaluate_gate_rejects_under_strict_threshold(
    tmp_path: Path,
    housing_cfg: dict[str, Any],
    trained_housing_artifacts: dict[str, Any],
) -> None:
    report_path = tmp_path / "rejected_report.html"
    eval_res = run_evaluate_gate(
        test_dataset_path=str(trained_housing_artifacts["test_path"]),
        model_dir=str(trained_housing_artifacts["model_dir"]),
        residual_report_path=str(report_path),
        target_column=housing_cfg["data"]["target_column"],
        max_rmse=1000.0,
        min_r2=0.80,
        model_display_name=housing_cfg["name"],
    )
    assert eval_res["promote"] == "false"
    assert "REJECT" in report_path.read_text(encoding="utf-8")

    rejection_msg = run_log_rejection(
        model_display_name=housing_cfg["name"],
        rmse=eval_res["rmse"],
        max_rmse=1000.0,
        r2=eval_res["r2"],
        reason=eval_res["reason"],
    )
    assert "REJECTED" in rejection_msg


def test_retail_model_trains_and_passes_gate(
    tmp_path: Path,
    repo_root: Path,
    retail_cfg: dict[str, Any],
) -> None:
    raw_path = tmp_path / "retail_raw.parquet"
    train_path = tmp_path / "retail_train.parquet"
    test_path = tmp_path / "retail_test.parquet"
    model_dir = tmp_path / "retail_model"
    report_path = tmp_path / "retail_report.html"

    run_ingest_data(str(repo_root / retail_cfg["data"]["local_path"]), str(raw_path))
    run_validate_split(
        raw_dataset_path=str(raw_path),
        train_dataset_path=str(train_path),
        test_dataset_path=str(test_path),
        numeric_features=retail_cfg["data"]["numeric_features"],
        categorical_features=retail_cfg["data"]["categorical_features"],
        target_column=retail_cfg["data"]["target_column"],
    )
    hyper = retail_cfg["training"]["hyperparameters"]
    run_train_model(
        train_dataset_path=str(train_path),
        model_output_dir=str(model_dir),
        numeric_features=retail_cfg["data"]["numeric_features"],
        categorical_features=retail_cfg["data"]["categorical_features"],
        target_column=retail_cfg["data"]["target_column"],
        max_iter=hyper["max_iter"],
        learning_rate=hyper["learning_rate"],
        max_depth=hyper["max_depth"],
        l2_regularization=hyper["l2_regularization"],
    )
    eval_res = run_evaluate_gate(
        test_dataset_path=str(test_path),
        model_dir=str(model_dir),
        residual_report_path=str(report_path),
        target_column=retail_cfg["data"]["target_column"],
        max_rmse=retail_cfg["evaluation"]["max_rmse"],
        min_r2=retail_cfg["evaluation"]["min_r2"],
        model_display_name=retail_cfg["name"],
    )
    assert eval_res["promote"] == "true"
    assert eval_res["r2"] > 0.85


def test_register_deploy_monitor_dry_run_and_canary_math() -> None:
    split = compute_canary_traffic_split({"champion-1": 100}, canary_traffic_pct=10)
    assert split == {"0": 10, "champion-1": 90}
    assert sum(split.values()) == 100

    first_split = compute_canary_traffic_split({}, canary_traffic_pct=10)
    assert first_split == {"0": 100}

    reg = run_register_model(
        model_uri="gs://YOUR_PROJECT_ID-mlops-demo/pipeline_root/model_artifact",
        model_display_name="housing-price-predictor",
        serving_image_uri="us-central1-docker.pkg.dev/YOUR_PROJECT_ID/mlops-containers/mlops-serving:latest",
        project_id="YOUR_PROJECT_ID",
        region="us-central1",
        rmse=21500.0,
        r2=0.92,
        git_sha="abc1234",
        dry_run=True,
    )
    assert reg["version_alias"] == "champion"
    assert reg["is_first_version"] is True

    dep = run_deploy_canary(
        project_id="YOUR_PROJECT_ID",
        region="us-central1",
        endpoint_display_name="housing-price-predictor-endpoint",
        model_resource_name=reg["model_resource_name"],
        model_version_id=reg["model_version_id"],
        is_first_version=False,
        bq_logging_uri="bq://YOUR_PROJECT_ID.mlops_demo.housing_prediction_logs",
        canary_traffic_pct=10,
        dry_run=True,
    )
    assert dep["traffic_split"]["0"] == 10
    assert sum(dep["traffic_split"].values()) == 100

    mon = run_configure_monitor(
        project_id="YOUR_PROJECT_ID",
        region="us-central1",
        model_display_name="housing-price-predictor",
        model_resource_name=reg["model_resource_name"],
        model_version_id=reg["model_version_id"],
        endpoint_resource_name=dep["endpoint_resource_name"],
        baseline_bq_uri="bq://YOUR_PROJECT_ID.mlops_demo.housing_baseline",
        prediction_logs_bq_uri="bq://YOUR_PROJECT_ID.mlops_demo.housing_prediction_logs",
        dry_run=True,
    )
    assert mon["monitor_status"] == "DRY_RUN_CONFIGURED"
    assert mon["spec"]["training_dataset"]["bigquery_uri"].endswith("housing_baseline")


def test_auto_discovered_feature_engineering_components(repo_root: Path) -> None:
    """Validate any custom KFP v2 feature engineering components in components/features/."""
    import importlib.util

    features_dir = repo_root / "components" / "features"
    assert features_dir.is_dir()

    sample_df = pd.DataFrame(
        [
            {
                "LotFrontage": 70.0,
                "LotArea": 8450,
                "OverallQual": 7,
                "YearBuilt": 2003,
                "GrLivArea": 1710,
                "GarageCars": 2,
                "SaleType": "WD",
                "Neighborhood": "CollgCr",
                "SalePrice": 208500.0,
            }
        ]
    )

    for mod_path in sorted(features_dir.glob("feature_eng_*.py")):
        spec = importlib.util.spec_from_file_location(mod_path.stem, mod_path)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        orig_cols = list(sample_df.columns)
        out_df = mod.run_dummy_feature_engineering(sample_df)
        assert list(sample_df.columns) == orig_cols
        assert "liv_area_to_lot_ratio" in out_df.columns
        assert "structure_age_years" in out_df.columns
        assert "quality_area_index" in out_df.columns
        assert hasattr(mod, "dummy_feature_engineering_op")
        op = mod.dummy_feature_engineering_op
        assert hasattr(op, "pipeline_spec") or hasattr(op, "component_spec")

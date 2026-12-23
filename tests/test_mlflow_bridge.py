"""Unit tests for the MLflow -> Vertex AI Model Registry bridge and Serverless Spark helper."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from fastapi.testclient import TestClient

from components.spark_preprocess import submit_dataproc_serverless_pyspark_batch
from deployment import mlflow_registry_bridge as bridge


@dataclass
class _FakeModelVersion:
    name: str
    version: str
    run_id: str
    source: str


@dataclass
class _FakeRunData:
    metrics: dict[str, float] = field(default_factory=dict)


@dataclass
class _FakeRun:
    data: _FakeRunData


class _FakeMlflowClient:
    def get_model_version_by_alias(self, name: str, alias: str) -> _FakeModelVersion:
        return _FakeModelVersion(
            name=name,
            version="3",
            run_id="run_987654",
            source=f"gs://YOUR_PROJECT_ID-mlops-demo/mlflow/{name}/v3/model.joblib",
        )

    def get_model_version(self, name: str, version: str) -> _FakeModelVersion:
        return _FakeModelVersion(
            name=name,
            version=version,
            run_id="run_123456",
            source=f"gs://YOUR_PROJECT_ID-mlops-demo/mlflow/{name}/v{version}/model.joblib",
        )

    def get_run(self, run_id: str) -> _FakeRun:
        return _FakeRun(data=_FakeRunData(metrics={"test_rmse": 23100.5, "test_r2": 0.927}))


def test_sync_mlflow_version_to_vertex_via_fake_mlflow_client() -> None:
    fake_client = _FakeMlflowClient()
    res = bridge.sync_mlflow_version_to_vertex(
        mlflow_model_name="housing-price-predictor",
        project_id="YOUR_PROJECT_ID",
        region="us-central1",
        serving_image_uri="us-central1-docker.pkg.dev/YOUR_PROJECT_ID/mlops-containers/mlops-serving:latest",
        alias="champion",
        mlflow_client=fake_client,
        dry_run=True,
    )
    assert res["status"] == "DRY_RUN_MIRRORED"
    assert res["vertex_version_aliases"] == ["champion", "default"]
    assert res["labels"]["mlflow_run_id"] == "run_987654"
    assert res["labels"]["mlflow_version"] == "3"
    assert res["artifact_uri"].endswith("/mlflow/housing-price-predictor/v3")
    assert res["mlflow_metadata"]["metrics"]["test_rmse"] == 23100.5


def test_mlflow_registry_webhook_endpoint(monkeypatch: Any) -> None:
    monkeypatch.setenv("DRY_RUN", "true")
    client = TestClient(bridge.app)

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"

    resp = client.post(
        "/webhook/mlflow-registry",
        json={
            "event": "MODEL_VERSION_ALIAS_CREATED",
            "model_name": "housing-price-predictor",
            "version": "4",
            "alias": "challenger",
            "run_id": "mlflow-run-42",
            "source": "gs://YOUR_PROJECT_ID-mlops-demo/mlflow/housing/v4/model.joblib",
            "metrics": {"test_rmse": 22950.0},
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "DRY_RUN_MIRRORED"
    assert "challenger" in body["vertex_version_aliases"]
    assert body["labels"]["mlflow_version"] == "4"

    bad = client.post(
        "/webhook/mlflow-registry",
        json={
            "event": "UNSUPPORTED_EVENT",
            "model_name": "housing-price-predictor",
        },
    )
    assert bad.status_code == 400


def test_dataproc_serverless_spark_batch_dry_run() -> None:
    res = submit_dataproc_serverless_pyspark_batch(
        project_id="YOUR_PROJECT_ID",
        region="us-central1",
        spark_script_uri="gs://YOUR_PROJECT_ID-mlops-demo/spark/housing_pyspark_prep.py",
        input_uri="gs://YOUR_PROJECT_ID-mlops-demo/data/housing-price-predictor/sample_housing.csv",
        output_uri="gs://YOUR_PROJECT_ID-mlops-demo/spark/preprocessed_housing",
        dry_run=True,
    )
    assert res["state"] == "DRY_RUN_SUCCEEDED"
    assert res["batch_resource_name"].startswith("projects/YOUR_PROJECT_ID/locations/us-central1/batches/")
    assert res["args"] == [
        "--input-uri",
        "gs://YOUR_PROJECT_ID-mlops-demo/data/housing-price-predictor/sample_housing.csv",
        "--output-uri",
        "gs://YOUR_PROJECT_ID-mlops-demo/spark/preprocessed_housing",
    ]

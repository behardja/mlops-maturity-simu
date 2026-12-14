"""FastAPI serving container contract tests verifying zero training-serving skew."""

from __future__ import annotations

from typing import Any

import joblib
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from serving import app as serving_module


def test_health_unloaded_returns_503() -> None:
    serving_module.state.model = None
    serving_module.state.load_error = "No model loaded"
    client = TestClient(serving_module.app)
    resp = client.get("/health")
    assert resp.status_code == 503


def test_predict_matches_trained_pipeline_with_zero_skew(
    trained_housing_artifacts: dict[str, Any],
    housing_cfg: dict[str, Any],
) -> None:
    model_dir = trained_housing_artifacts["model_dir"]
    serving_module.load_model(str(model_dir))
    client = TestClient(serving_module.app)

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["model_loaded"] is True

    raw_instances = [
        housing_cfg["serving"]["sample_instance"],
        {
            "LotFrontage": None,
            "LotArea": 11200,
            "OverallQual": 8,
            "YearBuilt": 2015,
            "GrLivArea": 2350,
            "GarageCars": 3,
            "SaleType": "New",
            "Neighborhood": "UnseenNewNeighborhood",
        },
    ]

    resp = client.post("/predict", json={"instances": raw_instances})
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["predictions"]) == 2
    assert all(p > 50000.0 for p in body["predictions"])

    # Verify trailing-slash safety alias returns identical scores.
    resp_slash = client.post("/predict/", json={"instances": raw_instances})
    assert resp_slash.status_code == 200
    assert resp_slash.json()["predictions"] == pytest.approx(body["predictions"])

    # Verify bit-for-bit parity with direct sklearn Pipeline prediction (zero skew).
    direct_pipeline = joblib.load(model_dir / "model.joblib")
    expected = [float(x) for x in direct_pipeline.predict(pd.DataFrame(raw_instances))]
    assert body["predictions"] == pytest.approx(expected, rel=1e-9)


def test_predict_rejects_empty_instances(
    trained_housing_artifacts: dict[str, Any],
) -> None:
    serving_module.load_model(str(trained_housing_artifacts["model_dir"]))
    client = TestClient(serving_module.app)
    resp = client.post("/predict", json={"instances": []})
    assert resp.status_code == 422

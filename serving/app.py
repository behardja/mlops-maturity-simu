"""Decoupled FastAPI serving container for Vertex AI Custom Prediction Endpoints.

Loads a serialized scikit-learn Pipeline (model.joblib) from AIP_STORAGE_URI at
startup (supporting both gs:// Cloud Storage URIs and local filesystem paths).
Accepts raw domain JSON features under {"instances": [...]} so preprocessing
executes inside the bundled Pipeline with zero training-serving skew.
"""

from __future__ import annotations

import logging
import os
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

logger = logging.getLogger("vertex_mlops_serving")
logging.basicConfig(level=logging.INFO)


class PredictRequest(BaseModel):
    instances: list[dict[str, Any]] = Field(..., min_length=1)
    parameters: dict[str, Any] | None = None


class PredictResponse(BaseModel):
    predictions: list[float]
    model_metadata: dict[str, Any] = Field(default_factory=dict)


class ModelState:
    def __init__(self) -> None:
        self.model: Any | None = None
        self.model_uri: str = ""
        self.load_error: str | None = None


state = ModelState()


def _download_gcs_artifact(gcs_uri: str, target_dir: Path) -> Path:
    from google.cloud import storage

    stripped = gcs_uri.removeprefix("gs://")
    bucket_name, _, prefix = stripped.partition("/")
    client = storage.Client()
    bucket = client.bucket(bucket_name)

    if prefix.endswith(".joblib"):
        local_file = target_dir / Path(prefix).name
        bucket.blob(prefix).download_to_filename(str(local_file))
        return local_file

    normalized_prefix = prefix.rstrip("/")
    candidate_blob = (
        f"{normalized_prefix}/model.joblib" if normalized_prefix else "model.joblib"
    )
    blob = bucket.blob(candidate_blob)
    if blob.exists():
        local_file = target_dir / "model.joblib"
        blob.download_to_filename(str(local_file))
        return local_file

    for item in bucket.list_blobs(prefix=normalized_prefix):
        if item.name.endswith(".joblib"):
            local_file = target_dir / Path(item.name).name
            item.download_to_filename(str(local_file))
            return local_file

    raise FileNotFoundError(f"No .joblib model artifact found under {gcs_uri}")


def resolve_model_file(storage_uri: str, work_dir: Path | None = None) -> Path:
    if not storage_uri:
        raise ValueError("AIP_STORAGE_URI is empty or unset.")

    if storage_uri.startswith("gs://"):
        download_dir = work_dir or Path(tempfile.mkdtemp(prefix="vertex_model_"))
        download_dir.mkdir(parents=True, exist_ok=True)
        return _download_gcs_artifact(storage_uri, download_dir)

    local_path = Path(storage_uri)
    if local_path.is_file():
        return local_path
    if local_path.is_dir():
        direct = local_path / "model.joblib"
        if direct.exists():
            return direct
        matches = sorted(local_path.glob("*.joblib"))
        if matches:
            return matches[0]
    raise FileNotFoundError(f"Model artifact not found at {storage_uri}")


def load_model(storage_uri: str | None = None) -> Any:
    uri = storage_uri if storage_uri is not None else os.environ.get("AIP_STORAGE_URI", "")
    state.model_uri = uri
    if not uri:
        state.model = None
        state.load_error = "AIP_STORAGE_URI is not set."
        logger.warning(state.load_error)
        return None
    try:
        model_file = resolve_model_file(uri)
        state.model = joblib.load(model_file)
        state.load_error = None
        logger.info("Loaded model artifact from %s (%s)", uri, model_file)
        return state.model
    except Exception as exc:
        state.model = None
        state.load_error = str(exc)
        logger.exception("Failed to load model from %s", uri)
        return None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if state.model is None and os.environ.get("AIP_STORAGE_URI"):
        load_model()
    yield


app = FastAPI(
    title="Vertex AI MLOps Decoupled Serving Container",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health")
def health() -> dict[str, Any]:
    if state.model is None:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "unhealthy",
                "model_loaded": False,
                "error": state.load_error or "Model not loaded",
            },
        )
    return {
        "status": "healthy",
        "model_loaded": True,
        "model_uri": state.model_uri,
    }


def _run_prediction(payload: PredictRequest) -> PredictResponse:
    if state.model is None:
        raise HTTPException(
            status_code=503,
            detail="Model is not loaded. Verify AIP_STORAGE_URI.",
        )
    try:
        df = pd.DataFrame(payload.instances)
        if df.empty:
            raise HTTPException(status_code=400, detail="instances must not be empty.")
        preds = state.model.predict(df)
        pred_list = [float(p) for p in preds]
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Inference failed")
        raise HTTPException(status_code=400, detail=f"Inference error: {exc}") from exc

    return PredictResponse(
        predictions=pred_list,
        model_metadata={
            "model_uri": state.model_uri,
            "instance_count": len(pred_list),
            "pipeline_type": type(state.model).__name__,
        },
    )


@app.post("/predict", response_model=PredictResponse)
def predict(payload: PredictRequest) -> PredictResponse:
    return _run_prediction(payload)


@app.post("/predict/", response_model=PredictResponse, include_in_schema=False)
def predict_trailing_slash(payload: PredictRequest) -> PredictResponse:
    return _run_prediction(payload)

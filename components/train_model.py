"""Step 3 — Leak-free sklearn Pipeline training + Vertex AI Experiments logging."""

import logging
from pathlib import Path
from typing import Any, NamedTuple

import joblib
import numpy as np
import pandas as pd
from kfp.dsl import Dataset, Input, Metrics, Model, Output
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from components import DEFAULT_COMPONENT_BASE_IMAGE, kfp_component, log_to_mlflow

logger = logging.getLogger(__name__)


def build_training_pipeline(
    numeric_features: list[str],
    categorical_features: list[str],
    max_iter: int = 200,
    learning_rate: float = 0.05,
    max_depth: int = 6,
    l2_regularization: float = 1.0,
    random_state: int = 42,
) -> Pipeline:
    """Create a self-contained preprocessing + HistGradientBoostingRegressor Pipeline."""
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    transformers: list[tuple[str, Any, list[str]]] = []
    if numeric_features:
        transformers.append(("num", numeric_transformer, numeric_features))
    if categorical_features:
        transformers.append(("cat", categorical_transformer, categorical_features))

    preprocessor = ColumnTransformer(transformers=transformers, remainder="drop")
    regressor = HistGradientBoostingRegressor(
        max_iter=max_iter,
        learning_rate=learning_rate,
        max_depth=max_depth,
        l2_regularization=l2_regularization,
        random_state=random_state,
    )
    return Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("regressor", regressor),
        ]
    )


def run_train_model(
    train_dataset_path: str,
    model_output_dir: str,
    numeric_features: list[str],
    categorical_features: list[str],
    target_column: str,
    max_iter: int = 200,
    learning_rate: float = 0.05,
    max_depth: int = 6,
    l2_regularization: float = 1.0,
    random_state: int = 42,
    project_id: str = "",
    region: str = "",
    experiment_name: str = "",
    run_name: str = "",
    git_sha: str = "local",
) -> dict[str, Any]:
    """Fit the bundled sklearn Pipeline on train_dataset and save model.joblib."""
    train_df = pd.read_parquet(train_dataset_path)
    feature_cols = [*numeric_features, *categorical_features]
    x_train = train_df[feature_cols]
    y_train = train_df[target_column].astype(float).to_numpy()

    pipeline = build_training_pipeline(
        numeric_features=numeric_features,
        categorical_features=categorical_features,
        max_iter=max_iter,
        learning_rate=learning_rate,
        max_depth=max_depth,
        l2_regularization=l2_regularization,
        random_state=random_state,
    )
    pipeline.fit(x_train, y_train)

    preds = np.asarray(pipeline.predict(x_train), dtype=float)
    train_rmse = float(root_mean_squared_error(y_train, preds))
    train_mae = float(mean_absolute_error(y_train, preds))
    train_r2 = float(r2_score(y_train, preds))

    out_dir = Path(model_output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    model_file = out_dir / "model.joblib"
    joblib.dump(pipeline, model_file)

    if project_id and region and experiment_name:
        try:
            from google.cloud import aiplatform

            safe_run = (run_name or f"run-{git_sha[:7]}").lower().replace("_", "-")
            aiplatform.init(
                project=project_id,
                location=region,
                experiment=experiment_name,
            )
            try:
                run_ctx = aiplatform.start_run(run=safe_run, resume=True)
            except Exception:
                run_ctx = aiplatform.start_run(run=safe_run, resume=False)
            with run_ctx:
                aiplatform.log_params(
                    {
                        "algorithm": "HistGradientBoostingRegressor",
                        "max_iter": int(max_iter),
                        "learning_rate": float(learning_rate),
                        "max_depth": int(max_depth),
                        "l2_regularization": float(l2_regularization),
                        "train_rows": int(len(train_df)),
                        "git_sha": str(git_sha[:12]),
                    }
                )
                aiplatform.log_metrics(
                    {
                        "train_rmse": round(train_rmse, 4),
                        "train_mae": round(train_mae, 4),
                        "train_r2": round(train_r2, 4),
                    }
                )
        except Exception as exc:
            logger.warning("Vertex AI Experiments logging skipped: %s", exc)

        log_to_mlflow(
            experiment_name=experiment_name,
            run_name=(run_name or f"run-{git_sha[:7]}").lower().replace("_", "-"),
            params={
                "algorithm": "HistGradientBoostingRegressor",
                "max_iter": int(max_iter),
                "learning_rate": float(learning_rate),
                "max_depth": int(max_depth),
                "l2_regularization": float(l2_regularization),
                "train_rows": int(len(train_df)),
                "git_sha": str(git_sha[:12]),
            },
            metrics={
                "train_rmse": round(train_rmse, 4),
                "train_mae": round(train_mae, 4),
                "train_r2": round(train_r2, 4),
            },
            tags={"project_id": project_id, "region": region, "git_sha": str(git_sha[:12])},
        )

    return {
        "train_rmse": train_rmse,
        "train_mae": train_mae,
        "train_r2": train_r2,
        "model_file": str(model_file),
    }


@kfp_component(base_image=DEFAULT_COMPONENT_BASE_IMAGE)
def train_model_op(
    train_dataset: Input[Dataset],
    model_artifact: Output[Model],
    train_metrics: Output[Metrics],
    numeric_features_json: str,
    categorical_features_json: str,
    target_column: str,
    max_iter: int = 200,
    learning_rate: float = 0.05,
    max_depth: int = 6,
    l2_regularization: float = 1.0,
    random_state: int = 42,
    project_id: str = "",
    region: str = "",
    experiment_name: str = "",
    run_name: str = "",
    git_sha: str = "manual",
) -> NamedTuple(
    "TrainOutputs",
    [
        ("train_rmse", float),
        ("train_mae", float),
        ("train_r2", float),
        ("model_uri", str),
    ],
):
    import json
    from collections import namedtuple

    from components.train_model import run_train_model

    numeric_features = json.loads(numeric_features_json)
    categorical_features = json.loads(categorical_features_json)

    result = run_train_model(
        train_dataset_path=train_dataset.path,
        model_output_dir=model_artifact.path,
        numeric_features=numeric_features,
        categorical_features=categorical_features,
        target_column=target_column,
        max_iter=max_iter,
        learning_rate=learning_rate,
        max_depth=max_depth,
        l2_regularization=l2_regularization,
        random_state=random_state,
        project_id=project_id,
        region=region,
        experiment_name=experiment_name,
        run_name=run_name,
        git_sha=git_sha,
    )

    train_metrics.log_metric("train_rmse", round(result["train_rmse"], 4))
    train_metrics.log_metric("train_mae", round(result["train_mae"], 4))
    train_metrics.log_metric("train_r2", round(result["train_r2"], 4))
    model_artifact.metadata["framework"] = "scikit-learn"
    model_artifact.metadata["algorithm"] = "HistGradientBoostingRegressor"
    model_artifact.metadata["git_sha"] = git_sha

    Outputs = namedtuple(
        "TrainOutputs", ["train_rmse", "train_mae", "train_r2", "model_uri"]
    )
    return Outputs(
        train_rmse=result["train_rmse"],
        train_mae=result["train_mae"],
        train_r2=result["train_r2"],
        model_uri=model_artifact.uri,
    )

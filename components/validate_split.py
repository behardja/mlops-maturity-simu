"""Step 2 — Pandera schema validation, optional Serverless Spark prep, and leak-free split."""

from pathlib import Path
from typing import Any, NamedTuple

import pandas as pd
import pandera.pandas as pa
from kfp.dsl import Dataset, Input, Output
from sklearn.model_selection import train_test_split

from components import DEFAULT_COMPONENT_BASE_IMAGE, DEFAULT_SPARK_SCRIPT_URI, kfp_component


def build_validation_schema(
    numeric_features: list[str],
    categorical_features: list[str],
    target_column: str,
) -> pa.DataFrameSchema:
    """Build a Pandera schema enforcing required feature types and target sanity."""
    columns: dict[str, pa.Column] = {}
    for col in numeric_features:
        columns[col] = pa.Column(
            dtype=None,
            nullable=True,
            coerce=False,
            checks=pa.Check(
                lambda s: pd.api.types.is_numeric_dtype(s),
                error=f"Column '{col}' must be numeric",
            ),
        )
    for col in categorical_features:
        columns[col] = pa.Column(
            dtype=None,
            nullable=True,
            coerce=False,
        )
    columns[target_column] = pa.Column(
        dtype=None,
        nullable=False,
        checks=[
            pa.Check(
                lambda s: pd.api.types.is_numeric_dtype(s),
                error=f"Target '{target_column}' must be numeric",
            ),
            pa.Check.ge(0, error=f"Target '{target_column}' must be non-negative"),
        ],
    )
    return pa.DataFrameSchema(columns, strict=False, ordered=False)


def run_validate_split(
    raw_dataset_path: str,
    train_dataset_path: str,
    test_dataset_path: str,
    numeric_features: list[str],
    categorical_features: list[str],
    target_column: str,
    test_size: float = 0.2,
    random_state: int = 42,
    project_id: str = "",
    region: str = "us-central1",
    bq_dataset: str = "",
    baseline_table: str = "",
    use_serverless_spark: bool = False,
    spark_script_uri: str = "",
    staging_bucket: str = "",
) -> dict[str, Any]:
    """Validate raw data with Pandera, optionally run Dataproc Serverless Spark, and split train/test."""
    spark_batch_info: dict[str, Any] = {}
    if use_serverless_spark and project_id and project_id != "YOUR_PROJECT_ID":
        from components.spark_preprocess import submit_dataproc_serverless_pyspark_batch

        resolved_script = spark_script_uri or DEFAULT_SPARK_SCRIPT_URI
        spark_out_uri = (
            f"{staging_bucket.rstrip('/')}/spark/preprocessed_housing"
            if staging_bucket
            else f"gs://{project_id}-mlops-demo/spark/preprocessed_housing"
        )
        spark_batch_info = submit_dataproc_serverless_pyspark_batch(
            project_id=project_id,
            region=region,
            spark_script_uri=resolved_script,
            input_uri=raw_dataset_path,
            output_uri=spark_out_uri,
            wait=True,
        )

    df = pd.read_parquet(raw_dataset_path)
    required_cols = [*numeric_features, *categorical_features, target_column]
    missing = [col for col in required_cols if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns in raw dataset: {missing}")

    df = df[required_cols].copy()
    schema = build_validation_schema(numeric_features, categorical_features, target_column)
    validated_df = schema.validate(df, lazy=True)

    # Split strictly BEFORE any imputation, scaling, or encoding to prevent leakage.
    train_df, test_df = train_test_split(
        validated_df,
        test_size=test_size,
        random_state=random_state,
    )

    train_out = Path(train_dataset_path)
    test_out = Path(test_dataset_path)
    train_out.parent.mkdir(parents=True, exist_ok=True)
    test_out.parent.mkdir(parents=True, exist_ok=True)
    train_df.to_parquet(train_out, index=False)
    test_df.to_parquet(test_out, index=False)

    baseline_bq_uri = ""
    if project_id and project_id != "YOUR_PROJECT_ID" and bq_dataset and baseline_table:
        from google.cloud import bigquery

        table_id = f"{project_id}.{bq_dataset}.{baseline_table}"
        bq_client = bigquery.Client(project=project_id)
        job_config = bigquery.LoadJobConfig(
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        )
        load_job = bq_client.load_table_from_dataframe(
            train_df, table_id, job_config=job_config
        )
        load_job.result()
        baseline_bq_uri = f"bq://{table_id}"

    return {
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "validation_status": "PASSED",
        "baseline_bq_uri": baseline_bq_uri,
        "spark_batch": spark_batch_info.get("batch_resource_name", ""),
    }


@kfp_component(base_image=DEFAULT_COMPONENT_BASE_IMAGE)
def validate_split_op(
    raw_dataset: Input[Dataset],
    train_dataset: Output[Dataset],
    test_dataset: Output[Dataset],
    numeric_features_json: str,
    categorical_features_json: str,
    target_column: str,
    test_size: float = 0.2,
    random_state: int = 42,
    project_id: str = "",
    region: str = "us-central1",
    bq_dataset: str = "",
    baseline_table: str = "",
    use_serverless_spark: bool = False,
    spark_script_uri: str = "",
    staging_bucket: str = "",
) -> NamedTuple(
    "SplitOutputs",
    [
        ("train_rows", int),
        ("test_rows", int),
        ("validation_status", str),
        ("baseline_bq_uri", str),
    ],
):
    import json
    from collections import namedtuple

    from components import DEFAULT_SPARK_SCRIPT_URI
    from components.validate_split import run_validate_split

    numeric_features = json.loads(numeric_features_json)
    categorical_features = json.loads(categorical_features_json)

    result = run_validate_split(
        raw_dataset_path=raw_dataset.path,
        train_dataset_path=train_dataset.path,
        test_dataset_path=test_dataset.path,
        numeric_features=numeric_features,
        categorical_features=categorical_features,
        target_column=target_column,
        test_size=test_size,
        random_state=random_state,
        project_id=project_id,
        region=region,
        bq_dataset=bq_dataset,
        baseline_table=baseline_table,
        use_serverless_spark=use_serverless_spark,
        spark_script_uri=spark_script_uri,
        staging_bucket=staging_bucket,
    )

    resolved_spark_uri = spark_script_uri or DEFAULT_SPARK_SCRIPT_URI
    train_dataset.metadata["row_count"] = result["train_rows"]
    train_dataset.metadata["baseline_bq_uri"] = result["baseline_bq_uri"]
    train_dataset.metadata["spark_script_uri"] = resolved_spark_uri
    train_dataset.metadata["spark_mode"] = (
        "dataproc_serverless_batch" if use_serverless_spark else "in_process_pandera"
    )
    test_dataset.metadata["row_count"] = result["test_rows"]
    test_dataset.metadata["spark_script_uri"] = resolved_spark_uri

    Outputs = namedtuple(
        "SplitOutputs",
        ["train_rows", "test_rows", "validation_status", "baseline_bq_uri"],
    )
    return Outputs(
        train_rows=result["train_rows"],
        test_rows=result["test_rows"],
        validation_status=result["validation_status"],
        baseline_bq_uri=result["baseline_bq_uri"],
    )

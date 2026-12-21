"""Step 1 — Data ingestion component (local CSV/Parquet, GCS, or BigQuery)."""

from pathlib import Path
from typing import Any, NamedTuple

import pandas as pd
from kfp.dsl import Dataset, Output

from components import DEFAULT_COMPONENT_BASE_IMAGE, kfp_component


def run_ingest_data(
    source_uri: str,
    output_dataset_path: str,
    project_id: str = "",
    bq_table: str = "",
) -> dict[str, Any]:
    """Load raw training data from BigQuery, GCS, or local disk and save Parquet."""
    resolved_source = bq_table or source_uri

    if resolved_source.startswith("bq://"):
        from google.cloud import bigquery

        table_ref = resolved_source.removeprefix("bq://")
        client = bigquery.Client(project=project_id or None)
        df = client.query(f"SELECT * FROM `{table_ref}`").to_dataframe()
    elif resolved_source.startswith("gs://"):
        import tempfile

        from google.cloud import storage

        stripped = resolved_source.removeprefix("gs://")
        bucket_name, _, blob_name = stripped.partition("/")
        client = storage.Client(project=project_id or None)
        with tempfile.NamedTemporaryFile(
            suffix=Path(blob_name).suffix or ".csv", delete=False
        ) as tmp:
            client.bucket(bucket_name).blob(blob_name).download_to_filename(tmp.name)
            tmp_path = tmp.name
        df = (
            pd.read_parquet(tmp_path)
            if blob_name.endswith(".parquet")
            else pd.read_csv(tmp_path)
        )
    else:
        local_path = Path(resolved_source)
        if not local_path.exists():
            alt_path = Path("/app") / resolved_source
            if alt_path.exists():
                local_path = alt_path
            else:
                raise FileNotFoundError(f"Source dataset not found: {resolved_source}")
        df = (
            pd.read_parquet(local_path)
            if local_path.suffix == ".parquet"
            else pd.read_csv(local_path)
        )

    if df.empty:
        raise ValueError(f"Ingested dataset from {resolved_source} is empty.")

    out_path = Path(output_dataset_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out_path, index=False)

    return {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "columns": list(df.columns),
        "source_resolved": resolved_source,
    }


@kfp_component(base_image=DEFAULT_COMPONENT_BASE_IMAGE)
def ingest_data_op(
    source_uri: str,
    project_id: str,
    raw_dataset: Output[Dataset],
    bq_table: str = "",
) -> NamedTuple(
    "IngestOutputs",
    [("row_count", int), ("column_count", int), ("source_resolved", str)],
):
    from collections import namedtuple

    from components.ingest_data import run_ingest_data

    result = run_ingest_data(
        source_uri=source_uri,
        output_dataset_path=raw_dataset.path,
        project_id=project_id,
        bq_table=bq_table,
    )
    raw_dataset.metadata["row_count"] = result["row_count"]
    raw_dataset.metadata["column_count"] = result["column_count"]
    raw_dataset.metadata["source_uri"] = result["source_resolved"]
    raw_dataset.metadata["pipeline_version"] = "spark-v2"

    Outputs = namedtuple(
        "IngestOutputs", ["row_count", "column_count", "source_resolved"]
    )
    return Outputs(
        row_count=result["row_count"],
        column_count=result["column_count"],
        source_resolved=result["source_resolved"],
    )

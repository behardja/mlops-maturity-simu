"""Snowflake -> GCS / BigQuery federated export connector reference.

Reads connection parameters from Secret Manager / environment variables (never
hardcoded credentials), executes a parameterized COPY INTO or query export,
and writes Parquet into the Vertex AI staging bucket for KFP v2 ingestion.
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SnowflakeExportConfig:
    account: str
    warehouse: str
    database: str
    schema: str
    table: str
    gcs_destination_uri: str
    bq_destination_table: str = ""
    gcp_project_id: str = "YOUR_PROJECT_ID"


def build_copy_into_sql(cfg: SnowflakeExportConfig, storage_integration: str) -> str:
    """Build an auditable Snowflake COPY INTO GCS Parquet SQL statement."""
    return (
        f"COPY INTO '{cfg.gcs_destination_uri}'\n"
        f"FROM {cfg.database}.{cfg.schema}.{cfg.table}\n"
        f"STORAGE_INTEGRATION = {storage_integration}\n"
        "FILE_FORMAT = (TYPE = PARQUET COMPRESSION = SNAPPY)\n"
        "HEADER = TRUE\n"
        "OVERWRITE = TRUE;"
    )


def export_snowflake_table(
    cfg: SnowflakeExportConfig,
    storage_integration: str = "GCP_MLOPS_STORAGE_INT",
    dry_run: bool = True,
) -> dict[str, Any]:
    """Execute or preview a Snowflake -> GCS Parquet export."""
    sql = build_copy_into_sql(cfg, storage_integration=storage_integration)
    if dry_run:
        return {
            "status": "DRY_RUN",
            "gcs_destination_uri": cfg.gcs_destination_uri,
            "sql": sql,
        }

    import snowflake.connector  # type: ignore[import-not-found]

    conn = snowflake.connector.connect(
        account=cfg.account,
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        warehouse=cfg.warehouse,
        database=cfg.database,
        schema=cfg.schema,
    )
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
    finally:
        conn.close()

    return {
        "status": "EXPORTED",
        "gcs_destination_uri": cfg.gcs_destination_uri,
        "rows_reported": len(rows),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export a Snowflake table to GCS Parquet.")
    parser.add_argument("--account", default=os.environ.get("SNOWFLAKE_ACCOUNT", "demo-account"))
    parser.add_argument("--warehouse", default="MLOPS_WH")
    parser.add_argument("--database", default="ANALYTICS")
    parser.add_argument("--schema", default="FEATURES")
    parser.add_argument("--table", default="HOUSING_FEATURES")
    parser.add_argument(
        "--gcs-uri",
        default="gs://YOUR_PROJECT_ID-mlops-demo/landing/snowflake/housing_features.parquet",
    )
    parser.add_argument("--execute", action="store_true", help="Run live query (default is dry-run).")
    args = parser.parse_args(argv)

    cfg = SnowflakeExportConfig(
        account=args.account,
        warehouse=args.warehouse,
        database=args.database,
        schema=args.schema,
        table=args.table,
        gcs_destination_uri=args.gcs_uri,
    )
    result = export_snowflake_table(cfg, dry_run=not args.execute)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

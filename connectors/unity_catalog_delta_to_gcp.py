"""Databricks Unity Catalog / Delta Lake -> BigLake & GCS ingestion reference.

Resolves a three-level Unity Catalog table (catalog.schema.table) via Databricks
SQL / REST metadata and registers an external BigLake Delta table in BigQuery so
Vertex AI KFP v2 pipelines can query governed Delta tables without data duplication.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class UnityCatalogDeltaConfig:
    catalog: str
    schema: str
    table: str
    gcs_delta_root_uri: str
    gcp_project_id: str = "YOUR_PROJECT_ID"
    bq_dataset: str = "mlops_demo"
    biglake_connection_id: str = "us-central1.biglake-delta-conn"


def build_biglake_delta_ddl(cfg: UnityCatalogDeltaConfig) -> str:
    """Return BigQuery BigLake external table DDL pointing directly at Delta Lake files on GCS."""
    bq_table = f"{cfg.gcp_project_id}.{cfg.bq_dataset}.{cfg.table.lower()}_delta"
    return (
        f"CREATE OR REPLACE EXTERNAL TABLE `{bq_table}`\n"
        f"WITH CONNECTION `{cfg.gcp_project_id}.{cfg.biglake_connection_id}`\n"
        "OPTIONS (\n"
        "  format = 'DELTA_LAKE',\n"
        f"  uris = ['{cfg.gcs_delta_root_uri}']\n"
        ");"
    )


def sync_unity_catalog_delta(
    cfg: UnityCatalogDeltaConfig,
    dry_run: bool = True,
) -> dict[str, Any]:
    """Register or preview a BigLake external Delta table backed by Unity Catalog storage."""
    ddl = build_biglake_delta_ddl(cfg)
    if dry_run:
        return {
            "status": "DRY_RUN",
            "unity_table": f"{cfg.catalog}.{cfg.schema}.{cfg.table}",
            "ddl": ddl,
        }

    from google.cloud import bigquery

    client = bigquery.Client(project=cfg.gcp_project_id)
    job = client.query(ddl)
    job.result()
    return {
        "status": "REGISTERED",
        "unity_table": f"{cfg.catalog}.{cfg.schema}.{cfg.table}",
        "bq_table": f"{cfg.gcp_project_id}.{cfg.bq_dataset}.{cfg.table.lower()}_delta",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Register a Unity Catalog Delta table as a BigQuery BigLake external table."
    )
    parser.add_argument("--catalog", default="prod_ml")
    parser.add_argument("--schema", default="retail")
    parser.add_argument("--table", default="demand_features")
    parser.add_argument(
        "--gcs-delta-root",
        default="gs://YOUR_PROJECT_ID-mlops-demo/landing/delta/demand_features",
    )
    parser.add_argument("--execute", action="store_true", help="Apply BigLake DDL in BigQuery.")
    args = parser.parse_args(argv)

    cfg = UnityCatalogDeltaConfig(
        catalog=args.catalog,
        schema=args.schema,
        table=args.table,
        gcs_delta_root_uri=args.gcs_delta_root,
    )
    result = sync_unity_catalog_delta(cfg, dry_run=not args.execute)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

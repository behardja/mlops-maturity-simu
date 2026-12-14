# Multi-Cloud Data Connectors (`connectors/`)

Enterprise tabular ML platforms rarely originate exclusively in Cloud Storage. These reference connectors ingest curated feature tables from external data platforms into Google Cloud (`BigQuery`, `BigLake`, and `Cloud Storage`) so the shared Vertex AI KFP v2 pipeline consumes a unified `gs://` or `bq://` source URI.

| Connector | Source Platform | GCP Target | Auth Pattern |
| --- | --- | --- | --- |
| `snowflake_to_gcp.py` | Snowflake Warehouse | BigQuery / GCS Parquet | Secret Manager + GCS Storage Integration |
| `unity_catalog_delta_to_gcp.py` | Databricks Unity Catalog (Delta Lake) | BigLake External Table / GCS Parquet | OAuth M2M / Workload Identity Federation |
| `s3_gcs_transfer.tf` | AWS S3 Buckets | GCS Landing Bucket (`Storage Transfer Service`) | Keyless AWS IAM Role Federation |

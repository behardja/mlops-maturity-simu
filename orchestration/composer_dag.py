"""Cloud Composer 2 / Apache Airflow DAG for scheduled Vertex AI Continuous Training.

Runs weekly data freshness validation in BigQuery before launching the versioned
KFP v2 pipeline template from Artifact Registry for each registered model.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta

PROJECT_ID = "YOUR_PROJECT_ID"
REGION = "us-central1"
PIPELINE_ROOT = "gs://YOUR_PROJECT_ID-mlops-demo/pipeline_root"
SERVICE_ACCOUNT = "mlops-cd-deployer@YOUR_PROJECT_ID.iam.gserviceaccount.com"
TEMPLATE_URI = (
    "https://us-central1-kfp.pkg.dev/YOUR_PROJECT_ID/mlops-pipelines/"
    "vertex-mlops-training-pipeline/latest"
)
SERVING_IMAGE_URI = (
    "us-central1-docker.pkg.dev/YOUR_PROJECT_ID/mlops-containers/mlops-serving:latest"
)

DEFAULT_ARGS = {
    "owner": "mlops-platform",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}

try:
    from airflow import DAG
    from airflow.providers.google.cloud.operators.bigquery import BigQueryCheckOperator
    from airflow.providers.google.cloud.operators.vertex_ai.pipeline_job import (
        RunPipelineJobOperator,
    )

    with DAG(
        dag_id="vertex_mlops_scheduled_ct",
        default_args=DEFAULT_ARGS,
        description="Scheduled BigQuery freshness gate + Vertex AI KFP v2 retraining DAG",
        schedule="0 3 * * 1",
        start_date=datetime(2025, 1, 1),
        catchup=False,
        tags=["vertex-ai", "mlops", "continuous-training"],
    ) as dag:
        check_housing_freshness = BigQueryCheckOperator(
            task_id="check_housing_baseline_rows",
            sql=f"SELECT COUNT(*) > 100 FROM `{PROJECT_ID}.mlops_demo.housing_baseline`",
            use_legacy_sql=False,
            location=REGION,
        )

        run_housing_ct = RunPipelineJobOperator(
            task_id="run_housing_price_predictor_ct",
            project_id=PROJECT_ID,
            region=REGION,
            display_name="composer-ct-housing-price-predictor-{{ ds_nodash }}",
            template_path=TEMPLATE_URI,
            pipeline_root=PIPELINE_ROOT,
            service_account=SERVICE_ACCOUNT,
            enable_caching=True,
            parameter_values={
                "project_id": PROJECT_ID,
                "region": REGION,
                "model_display_name": "housing-price-predictor",
                "endpoint_display_name": "housing-price-predictor-endpoint",
                "source_uri": (
                    "gs://YOUR_PROJECT_ID-mlops-demo/data/housing-price-predictor/"
                    "sample_housing.csv"
                ),
                "serving_image_uri": SERVING_IMAGE_URI,
                "numeric_features_json": json.dumps(
                    [
                        "LotFrontage",
                        "LotArea",
                        "OverallQual",
                        "YearBuilt",
                        "GrLivArea",
                        "GarageCars",
                    ]
                ),
                "categorical_features_json": json.dumps(["SaleType", "Neighborhood"]),
                "target_column": "SalePrice",
                "max_rmse": 45000.0,
                "git_sha": "composer",
            },
        )

        check_housing_freshness >> run_housing_ct
except ImportError:
    dag = None

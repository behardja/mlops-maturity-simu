"""7-step Vertex AI KFP v2 Continuous Training & Canary Promotion Pipeline."""

from kfp import dsl

from components.configure_monitor import configure_monitor_op
from components.deploy_canary import deploy_canary_op
from components.evaluate_gate import evaluate_gate_op, log_rejection_op
from components.ingest_data import ingest_data_op
from components.register_model import register_model_op
from components.train_model import train_model_op
from components.validate_split import validate_split_op


@dsl.pipeline(
    name="vertex-mlops-training-pipeline",
    description=(
        "End-to-end leak-free tabular MLOps pipeline: Ingest -> Serverless Spark & Pandera Split -> "
        "sklearn Pipeline Train -> Quality Gate & Residual Report -> Conditional Model Registry -> "
        "Canary Endpoint Deploy -> Model Monitoring v2."
    ),
)
def training_pipeline(
    project_id: str = "YOUR_PROJECT_ID",
    region: str = "us-central1",
    model_display_name: str = "housing-price-predictor",
    endpoint_display_name: str = "housing-price-predictor-endpoint",
    source_uri: str = "gs://YOUR_PROJECT_ID-mlops-demo/data/housing-price-predictor/sample_housing.csv",
    serving_image_uri: str = "us-central1-docker.pkg.dev/YOUR_PROJECT_ID/mlops-containers/mlops-serving:latest",
    numeric_features_json: str = '["LotFrontage", "LotArea", "OverallQual", "YearBuilt", "GrLivArea", "GarageCars"]',
    categorical_features_json: str = '["SaleType", "Neighborhood"]',
    target_column: str = "SalePrice",
    bq_dataset: str = "mlops_demo",
    baseline_table: str = "housing_baseline",
    prediction_logs_table: str = "housing_prediction_logs",
    experiment_name: str = "housing-price-predictor-exp",
    staging_bucket: str = "gs://YOUR_PROJECT_ID-mlops-demo",
    retrain_topic: str = "housing-price-predictor-retrain",
    bq_source_table: str = "",
    test_size: float = 0.2,
    random_state: int = 42,
    max_iter: int = 200,
    learning_rate: float = 0.05,
    max_depth: int = 6,
    l2_regularization: float = 1.0,
    max_rmse: float = 45000.0,
    min_r2: float = 0.80,
    canary_traffic_pct: int = 10,
    machine_type: str = "n1-standard-2",
    min_replica_count: int = 1,
    max_replica_count: int = 2,
    drift_threshold: float = 0.1,
    skew_threshold: float = 0.1,
    notification_email: str = "",
    git_sha: str = "manual",
    run_name: str = "",
    skip_endpoint_wait: bool = False,
    use_serverless_spark: bool = False,
    spark_script_uri: str = "gs://YOUR_PROJECT_ID-mlops-demo/spark/housing_pyspark_prep.py",
) -> None:
    """7-step KFP v2 DAG with caching on steps 1-3 and conditional promotion gate on steps 4-7."""
    # Step 1 — Ingest raw tabular dataset (cache enabled)
    ingest_task = ingest_data_op(
        source_uri=source_uri,
        project_id=project_id,
        bq_table=bq_source_table,
    )
    ingest_task.set_display_name("1. Ingest Data")
    ingest_task.set_caching_options(True)

    # Step 2 — Serverless Spark prep + Pandera validation + leak-free split + BQ baseline (cache enabled)
    validate_task = validate_split_op(
        raw_dataset=ingest_task.outputs["raw_dataset"],
        numeric_features_json=numeric_features_json,
        categorical_features_json=categorical_features_json,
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
    validate_task.set_display_name("2. Serverless Spark Preprocess & Split")
    validate_task.set_caching_options(True)

    # Step 3 — Train bundled sklearn Pipeline + log Vertex Experiment (cache enabled)
    train_task = train_model_op(
        train_dataset=validate_task.outputs["train_dataset"],
        numeric_features_json=numeric_features_json,
        categorical_features_json=categorical_features_json,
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
    train_task.set_display_name("3. Train sklearn Pipeline")
    train_task.set_caching_options(True)

    # Step 4 — Holdout evaluation quality gate + HTML residual report (cache disabled)
    eval_task = evaluate_gate_op(
        test_dataset=validate_task.outputs["test_dataset"],
        model_artifact=train_task.outputs["model_artifact"],
        target_column=target_column,
        max_rmse=max_rmse,
        min_r2=min_r2,
        project_id=project_id,
        region=region,
        model_display_name=model_display_name,
        experiment_name=experiment_name,
        run_name=run_name,
    )
    eval_task.set_display_name("4. Evaluate Quality Gate")
    eval_task.set_caching_options(False)

    prediction_logs_bq_uri = f"bq://{project_id}.{bq_dataset}.{prediction_logs_table}"

    # Steps 5-7 — Conditional promotion branch when candidate passes quality gate
    with dsl.If(eval_task.outputs["promote"] == "true", name="quality-gate-passed"):
        register_task = register_model_op(
            model_artifact=train_task.outputs["model_artifact"],
            model_display_name=model_display_name,
            serving_image_uri=serving_image_uri,
            project_id=project_id,
            region=region,
            rmse=eval_task.outputs["rmse"],
            r2=eval_task.outputs["r2"],
            git_sha=git_sha,
        )
        register_task.set_display_name("5. Register Versioned Model")
        register_task.set_caching_options(False)

        deploy_task = deploy_canary_op(
            project_id=project_id,
            region=region,
            endpoint_display_name=endpoint_display_name,
            model_resource_name=register_task.outputs["model_resource_name"],
            model_version_id=register_task.outputs["model_version_id"],
            is_first_version=register_task.outputs["is_first_version"],
            bq_logging_uri=prediction_logs_bq_uri,
            canary_traffic_pct=canary_traffic_pct,
            machine_type=machine_type,
            min_replica_count=min_replica_count,
            max_replica_count=max_replica_count,
            skip_endpoint_wait=skip_endpoint_wait,
        )
        deploy_task.set_display_name("6. Deploy Canary Endpoint")
        deploy_task.set_caching_options(False)

        monitor_task = configure_monitor_op(
            project_id=project_id,
            region=region,
            model_display_name=model_display_name,
            model_resource_name=register_task.outputs["model_resource_name"],
            model_version_id=register_task.outputs["model_version_id"],
            endpoint_resource_name=deploy_task.outputs["endpoint_resource_name"],
            baseline_bq_uri=validate_task.outputs["baseline_bq_uri"],
            prediction_logs_bq_uri=prediction_logs_bq_uri,
            drift_threshold=drift_threshold,
            skew_threshold=skew_threshold,
            notification_email=notification_email,
            pubsub_topic=retrain_topic,
            staging_bucket=staging_bucket,
        )
        monitor_task.set_display_name("7. Configure Model Monitor v2")
        monitor_task.set_caching_options(False)

    with dsl.Else(name="quality-gate-rejected"):
        reject_task = log_rejection_op(
            model_display_name=model_display_name,
            rmse=eval_task.outputs["rmse"],
            max_rmse=max_rmse,
            r2=eval_task.outputs["r2"],
            reason=eval_task.outputs["reason"],
        )
        reject_task.set_display_name("5b. Log Quality Gate Rejection")
        reject_task.set_caching_options(False)

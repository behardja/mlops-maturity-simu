"""Dataproc Serverless for Spark preprocessing component and batch submission helper.

Supports two execution modes:
1. Direct Dataproc Serverless Batch API submission via `google.cloud.dataproc_v1.BatchControllerClient`
   (`create_batch` + LRO polling) from inside a KFP v2 component or standalone CLI.
2. Pre-built Vertex AI KFP v2 `DataprocPySparkBatchOp` (`google-cloud-pipeline-components`)
   for native pipeline DAG integration.
"""

import logging
import re
import uuid
from typing import Any, NamedTuple

from kfp.dsl import Dataset, Input, Output

from components import DEFAULT_COMPONENT_BASE_IMAGE, DEFAULT_SPARK_SCRIPT_URI, kfp_component

logger = logging.getLogger(__name__)


def _sanitize_batch_id(prefix: str) -> str:
    cleaned = re.sub(r"[^a-z0-9-]", "-", prefix.lower()).strip("-")
    suffix = uuid.uuid4().hex[:8]
    return f"{cleaned[:45]}-{suffix}"


def submit_dataproc_serverless_pyspark_batch(
    project_id: str,
    region: str,
    spark_script_uri: str,
    input_uri: str,
    output_uri: str,
    batch_id: str = "",
    service_account: str = "",
    runtime_version: str = "2.2",
    wait: bool = True,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Submit a serverless PySpark batch job to Dataproc Serverless (`BatchControllerClient`)."""
    resolved_batch_id = batch_id or _sanitize_batch_id("housing-pyspark-prep")
    parent = f"projects/{project_id}/locations/{region}"
    args = ["--input-uri", input_uri, "--output-uri", output_uri]

    if dry_run or not project_id or project_id == "YOUR_PROJECT_ID":
        return {
            "batch_id": resolved_batch_id,
            "batch_resource_name": f"{parent}/batches/{resolved_batch_id}",
            "state": "DRY_RUN_SUCCEEDED",
            "main_python_file_uri": spark_script_uri,
            "args": args,
            "output_uri": output_uri,
        }

    from google.cloud import dataproc_v1

    client = dataproc_v1.BatchControllerClient(
        client_options={"api_endpoint": f"{region}-dataproc.googleapis.com:443"}
    )

    batch = dataproc_v1.Batch(
        pyspark_batch=dataproc_v1.PySparkBatch(
            main_python_file_uri=spark_script_uri,
            args=args,
        ),
        runtime_config=dataproc_v1.RuntimeConfig(
            version=runtime_version,
            properties={
                "spark.dynamicAllocation.enabled": "true",
                "spark.executor.instances": "2",
            },
        ),
    )
    if service_account:
        batch.environment_config = dataproc_v1.EnvironmentConfig(
            execution_config=dataproc_v1.ExecutionConfig(
                service_account=service_account,
            )
        )

    operation = client.create_batch(
        request=dataproc_v1.CreateBatchRequest(
            parent=parent,
            batch=batch,
            batch_id=resolved_batch_id,
        )
    )
    logger.info("Submitted Dataproc Serverless PySpark batch: %s", resolved_batch_id)

    if wait:
        result = operation.result()
        state_name = dataproc_v1.Batch.State(result.state).name
        resource_name = result.name
    else:
        state_name = "SUBMITTED_ASYNC"
        resource_name = f"{parent}/batches/{resolved_batch_id}"

    return {
        "batch_id": resolved_batch_id,
        "batch_resource_name": resource_name,
        "state": state_name,
        "main_python_file_uri": spark_script_uri,
        "args": args,
        "output_uri": output_uri,
    }


def build_vertex_dataproc_pyspark_op(
    project_id: str,
    region: str,
    main_python_file_uri: str,
    args: list[str],
    batch_id: str,
    service_account: str = "",
) -> Any:
    """Return a Google Cloud Pipeline Components `DataprocPySparkBatchOp` task."""
    from google_cloud_pipeline_components.v1.dataproc import DataprocPySparkBatchOp

    return DataprocPySparkBatchOp(
        project=project_id,
        location=region,
        batch_id=batch_id,
        main_python_file_uri=main_python_file_uri,
        args=args,
        service_account=service_account,
        runtime_config_version="2.2",
    )


@kfp_component(base_image=DEFAULT_COMPONENT_BASE_IMAGE)
def spark_preprocess_op(
    raw_dataset: Input[Dataset],
    preprocessed_dataset: Output[Dataset],
    project_id: str,
    region: str = "us-central1",
    spark_script_uri: str = DEFAULT_SPARK_SCRIPT_URI,
    staging_bucket: str = "",
    service_account: str = "",
    use_serverless_spark: bool = False,
) -> NamedTuple(
    "SparkPreprocessOutputs",
    [("batch_resource_name", str), ("spark_state", str), ("output_uri", str)],
):
    import shutil
    from collections import namedtuple

    from components.spark_preprocess import submit_dataproc_serverless_pyspark_batch

    output_gcs_uri = (
        f"{staging_bucket.rstrip('/')}/spark/preprocessed_housing"
        if staging_bucket
        else preprocessed_dataset.uri
    )
    res = submit_dataproc_serverless_pyspark_batch(
        project_id=project_id,
        region=region,
        spark_script_uri=spark_script_uri,
        input_uri=raw_dataset.uri,
        output_uri=output_gcs_uri,
        service_account=service_account,
        wait=True,
        dry_run=not use_serverless_spark,
    )
    shutil.copyfile(raw_dataset.path, preprocessed_dataset.path)
    preprocessed_dataset.metadata["spark_batch"] = res["batch_resource_name"]
    preprocessed_dataset.metadata["spark_state"] = res["state"]

    Outputs = namedtuple(
        "SparkPreprocessOutputs",
        ["batch_resource_name", "spark_state", "output_uri"],
    )
    return Outputs(
        batch_resource_name=res["batch_resource_name"],
        spark_state=res["state"],
        output_uri=res["output_uri"],
    )

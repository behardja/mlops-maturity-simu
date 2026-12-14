"""Verify KFP v2 pipeline compiles cleanly with caching and conditional promotion gates."""

from __future__ import annotations

from pathlib import Path

import yaml

from pipelines.compile_pipeline import compile_pipeline


def test_kfp_v2_pipeline_compiles_with_expected_dag_and_caching(tmp_path: Path) -> None:
    out_yaml = tmp_path / "training_pipeline.yaml"
    compiled = compile_pipeline(output_path=out_yaml)
    assert compiled.exists()

    spec = yaml.safe_load(compiled.read_text(encoding="utf-8"))
    assert spec["pipelineInfo"]["name"] == "vertex-mlops-training-pipeline"
    assert "deploymentSpec" in spec

    root_tasks = spec["root"]["dag"]["tasks"]
    # Steps 1-3 MUST have caching enabled.
    assert root_tasks["ingest-data-op"]["cachingOptions"]["enableCache"] is True
    assert root_tasks["validate-split-op"]["cachingOptions"]["enableCache"] is True
    assert root_tasks["train-model-op"]["cachingOptions"]["enableCache"] is True

    # Step 4 MUST have caching disabled (proto3 omits default enableCache=false).
    assert root_tasks["evaluate-gate-op"].get("cachingOptions", {}).get("enableCache", False) is False

    # Conditional promotion and rejection branches MUST exist in compiled components.
    components = spec["components"]
    all_subtasks = {}
    for comp in components.values():
        dag = comp.get("dag") or {}
        all_subtasks.update(dag.get("tasks") or {})

    for uncached_step in (
        "register-model-op",
        "deploy-canary-op",
        "configure-monitor-op",
        "log-rejection-op",
    ):
        assert uncached_step in all_subtasks, f"Missing pipeline step: {uncached_step}"
        assert all_subtasks[uncached_step].get("cachingOptions", {}).get("enableCache", False) is False

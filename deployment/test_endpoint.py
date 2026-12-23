"""Send raw domain JSON instances to a live Vertex AI Endpoint or local FastAPI container."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


from deployment import load_yaml_with_env  # noqa: E402


def _load_yaml(path: Path) -> dict[str, Any]:
    return load_yaml_with_env(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Test predictions against Vertex Endpoint or local server.")
    parser.add_argument("--model-dir", default="models/housing-price-predictor")
    parser.add_argument("--config", default="configs/defaults.yaml")
    parser.add_argument(
        "--local-url",
        default="",
        help="Optional local serving URL (e.g. http://localhost:8080/predict).",
    )
    parser.add_argument(
        "--instances-json",
        default="",
        help="Optional JSON list of raw feature dicts overriding model.yaml sample_instance.",
    )
    args = parser.parse_args(argv)

    defaults = _load_yaml(REPO_ROOT / args.config)
    model_cfg = _load_yaml(REPO_ROOT / args.model_dir / "model.yaml")

    if args.instances_json:
        instances = json.loads(args.instances_json)
    else:
        instances = [model_cfg["serving"]["sample_instance"]]

    t0 = time.perf_counter()
    if args.local_url:
        resp = requests.post(args.local_url, json={"instances": instances}, timeout=30)
        resp.raise_for_status()
        payload = resp.json()
        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        print(json.dumps({"target": args.local_url, "latency_ms": latency_ms, "response": payload}, indent=2))
        return 0

    from google.cloud import aiplatform

    aiplatform.init(project=defaults["project_id"], location=defaults["region"])
    endpoint_name = model_cfg["serving"]["endpoint_display_name"]
    endpoints = aiplatform.Endpoint.list(filter=f'display_name="{endpoint_name}"')
    if not endpoints:
        raise SystemExit(f"Endpoint '{endpoint_name}' not found in {defaults['project_id']}/{defaults['region']}.")

    endpoint = endpoints[0]
    prediction = endpoint.predict(instances=instances)
    latency_ms = round((time.perf_counter() - t0) * 1000, 1)
    print(
        json.dumps(
            {
                "endpoint": endpoint.resource_name,
                "deployed_model_id": prediction.deployed_model_id,
                "latency_ms": latency_ms,
                "predictions": prediction.predictions,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

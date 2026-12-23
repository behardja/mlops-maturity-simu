"""Simulate feature distribution drift, populate BQ prediction logs, and trigger Pub/Sub CT."""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


from deployment import load_yaml_with_env  # noqa: E402


def _load_yaml(path: Path) -> dict[str, Any]:
    return load_yaml_with_env(path)


def compute_psi(expected: np.ndarray, actual: np.ndarray, bins: int = 10) -> float:
    """Compute Population Stability Index (PSI) between baseline and drifted numeric samples."""
    expected = expected[~np.isnan(expected)]
    actual = actual[~np.isnan(actual)]
    if len(expected) == 0 or len(actual) == 0:
        return 0.0
    quantiles = np.linspace(0, 100, bins + 1)
    edges = np.unique(np.percentile(expected, quantiles))
    if len(edges) < 2:
        return 0.0
    edges[0] = -np.inf
    edges[-1] = np.inf
    exp_counts, _ = np.histogram(expected, bins=edges)
    act_counts, _ = np.histogram(actual, bins=edges)
    exp_pct = np.clip(exp_counts / max(len(expected), 1), 1e-4, 1.0)
    act_pct = np.clip(act_counts / max(len(actual), 1), 1e-4, 1.0)
    return float(np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct)))


def generate_drifted_instances(
    model_cfg: dict[str, Any],
    count: int = 25,
    severity: float = 2.2,
    seed: int = 99,
) -> list[dict[str, Any]]:
    """Create out-of-distribution raw JSON payloads by shifting numeric/categorical features."""
    rng = random.Random(seed)
    base = dict(model_cfg["serving"]["sample_instance"])
    numeric_cols = model_cfg["data"]["numeric_features"]
    cat_cols = model_cfg["data"]["categorical_features"]

    instances: list[dict[str, Any]] = []
    for idx in range(count):
        row = dict(base)
        for col in numeric_cols:
            val = row.get(col)
            if isinstance(val, (int, float)) and not math.isnan(val):
                shifted = val * severity * rng.uniform(0.9, 1.25)
                row[col] = int(round(shifted)) if isinstance(val, int) else round(shifted, 2)
        if cat_cols and idx % 3 == 0:
            row[cat_cols[-1]] = f"DRIFT_ZONE_{idx % 4}"
        instances.append(row)
    return instances


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Simulate feature drift and optionally trigger CT.")
    parser.add_argument("--model-dir", default="models/housing-price-predictor")
    parser.add_argument("--config", default="configs/defaults.yaml")
    parser.add_argument("--count", type=int, default=25, help="Number of drifted instances.")
    parser.add_argument("--severity", type=float, default=2.2, help="Numeric shift multiplier.")
    parser.add_argument("--send-endpoint", action="store_true", help="Send drifted traffic to live Vertex Endpoint.")
    parser.add_argument("--publish-pubsub", action="store_true", help="Publish retrain event to Pub/Sub CT topic.")
    args = parser.parse_args(argv)

    defaults = _load_yaml(REPO_ROOT / args.config)
    model_cfg = _load_yaml(REPO_ROOT / args.model_dir / "model.yaml")

    baseline_df = pd.read_csv(REPO_ROOT / model_cfg["data"]["local_path"])
    drifted = generate_drifted_instances(model_cfg, count=args.count, severity=args.severity)
    drifted_df = pd.DataFrame(drifted)

    psi_scores: dict[str, float] = {}
    for col in model_cfg["data"]["numeric_features"]:
        psi_scores[col] = round(
            compute_psi(
                baseline_df[col].to_numpy(dtype=float),
                drifted_df[col].to_numpy(dtype=float),
            ),
            4,
        )
    max_psi = max(psi_scores.values()) if psi_scores else 0.0
    threshold = float(model_cfg["monitoring"]["drift_threshold"])
    breached = max_psi > threshold

    summary: dict[str, Any] = {
        "model": model_cfg["name"],
        "drifted_instances": len(drifted),
        "feature_psi": psi_scores,
        "max_psi": max_psi,
        "drift_threshold": threshold,
        "threshold_breached": breached,
    }

    if args.send_endpoint:
        from google.cloud import aiplatform

        aiplatform.init(project=defaults["project_id"], location=defaults["region"])
        ep_name = model_cfg["serving"]["endpoint_display_name"]
        endpoints = aiplatform.Endpoint.list(filter=f'display_name="{ep_name}"')
        if not endpoints:
            raise SystemExit(f"Endpoint '{ep_name}' not found.")
        resp = endpoints[0].predict(instances=drifted)
        summary["endpoint_predictions_sent"] = len(resp.predictions)

    if args.publish_pubsub:
        from google.cloud import pubsub_v1

        publisher = pubsub_v1.PublisherClient()
        topic_path = publisher.topic_path(
            defaults["project_id"], model_cfg["monitoring"]["retrain_topic"]
        )
        event = {
            "model_name": model_cfg["name"],
            "model_dir": args.model_dir,
            "reason": "feature_drift_threshold_breached",
            "max_psi": max_psi,
            "drift_threshold": threshold,
            "triggered_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        msg_id = publisher.publish(topic_path, json.dumps(event).encode("utf-8")).result(timeout=30)
        summary["pubsub_topic"] = topic_path
        summary["pubsub_message_id"] = msg_id

    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

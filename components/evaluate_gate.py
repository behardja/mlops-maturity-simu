"""Step 4 — Model evaluation quality gate, HTML residual report, and rejection logger."""

import html
import logging
from pathlib import Path
from typing import Any, NamedTuple

import joblib
import numpy as np
import pandas as pd
from kfp.dsl import HTML, Dataset, Input, Metrics, Model, Output
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error

from components import DEFAULT_COMPONENT_BASE_IMAGE, kfp_component, log_to_mlflow

logger = logging.getLogger(__name__)


def _lookup_champion_rmse(
    project_id: str, region: str, model_display_name: str
) -> float | None:
    if not (project_id and region and model_display_name):
        return None
    try:
        from google.cloud import aiplatform

        aiplatform.init(project=project_id, location=region)
        models = aiplatform.Model.list(filter=f'display_name="{model_display_name}"')
        if not models:
            return None
        parent = models[0]
        champion = aiplatform.Model(f"{parent.resource_name}@champion")
        labels = champion.labels or {}
        if "eval_rmse_int" in labels:
            return float(labels["eval_rmse_int"]) / 100.0
    except Exception as exc:
        logger.info("No prior @champion RMSE found for %s: %s", model_display_name, exc)
    return None


def _render_residual_html(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    rmse: float,
    mae: float,
    r2: float,
    max_rmse: float,
    champion_rmse: float | None,
    promote: bool,
    reason: str,
    model_display_name: str,
) -> str:
    """Render a self-contained interactive SVG HTML evaluation & residual report."""
    residuals = y_true - y_pred
    lo = float(min(np.min(y_true), np.min(y_pred)))
    hi = float(max(np.max(y_true), np.max(y_pred)))
    span = max(hi - lo, 1e-6)

    width, height, pad = 520, 320, 40

    def sx(val: float) -> float:
        return pad + ((val - lo) / span) * (width - 2 * pad)

    def sy(val: float) -> float:
        return height - pad - ((val - lo) / span) * (height - 2 * pad)

    dots = []
    for actual, pred in zip(y_true, y_pred):
        err = actual - pred
        color = "#1a73e8" if abs(err) <= rmse else "#ea4335"
        dots.append(
            f'<circle cx="{sx(float(actual)):.1f}" cy="{sy(float(pred)):.1f}" r="3.5" '
            f'fill="{color}" fill-opacity="0.72">'
            f"<title>Actual: {actual:.2f} | Predicted: {pred:.2f} | Residual: {err:+.2f}</title>"
            "</circle>"
        )

    counts, edges = np.histogram(residuals, bins=12)
    max_count = max(int(np.max(counts)), 1)
    bar_w = (width - 2 * pad) / len(counts)
    bars = []
    for idx, count in enumerate(counts):
        bar_h = (int(count) / max_count) * (height - 2 * pad)
        bx = pad + idx * bar_w
        by = height - pad - bar_h
        bars.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{max(bar_w - 2, 1):.1f}" '
            f'height="{bar_h:.1f}" fill="#34a853" fill-opacity="0.78">'
            f"<title>Residual [{edges[idx]:.1f}, {edges[idx + 1]:.1f}]: {int(count)} rows</title>"
            "</rect>"
        )

    status_color = "#137333" if promote else "#c5221f"
    status_bg = "#e6f4ea" if promote else "#fce8e6"
    status_label = "PROMOTE — QUALITY GATE PASSED" if promote else "REJECT — QUALITY GATE FAILED"
    champ_str = f"{champion_rmse:,.2f}" if champion_rmse is not None else "None (v1 baseline)"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Evaluation Report — {html.escape(model_display_name or "model")}</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; margin: 24px; color: #202124; }}
    .banner {{ padding: 14px 18px; border-radius: 8px; background: {status_bg}; color: {status_color}; font-weight: 700; margin-bottom: 18px; }}
    .cards {{ display: flex; gap: 14px; flex-wrap: wrap; margin-bottom: 20px; }}
    .card {{ border: 1px solid #dadce0; border-radius: 8px; padding: 12px 16px; min-width: 145px; }}
    .card .label {{ font-size: 12px; color: #5f6368; text-transform: uppercase; }}
    .card .value {{ font-size: 22px; font-weight: 700; margin-top: 4px; }}
    .charts {{ display: flex; gap: 20px; flex-wrap: wrap; }}
    .panel {{ border: 1px solid #dadce0; border-radius: 8px; padding: 14px; }}
    h3 {{ margin: 0 0 10px 0; font-size: 15px; }}
  </style>
</head>
<body>
  <h1>Model Evaluation &amp; Residual Report</h1>
  <div class="banner">{status_label} — {html.escape(reason)}</div>
  <div class="cards">
    <div class="card"><div class="label">Holdout RMSE</div><div class="value">{rmse:,.2f}</div></div>
    <div class="card"><div class="label">Max RMSE Gate</div><div class="value">{max_rmse:,.2f}</div></div>
    <div class="card"><div class="label">Holdout MAE</div><div class="value">{mae:,.2f}</div></div>
    <div class="card"><div class="label">Holdout R2</div><div class="value">{r2:.4f}</div></div>
    <div class="card"><div class="label">Prior @champion RMSE</div><div class="value">{champ_str}</div></div>
  </div>
  <div class="charts">
    <div class="panel">
      <h3>Actual vs. Predicted (hover points for values)</h3>
      <svg width="{width}" height="{height}" viewBox="0 0 {width} {height}">
        <rect x="{pad}" y="{pad}" width="{width - 2 * pad}" height="{height - 2 * pad}" fill="#fafafa" stroke="#dadce0" />
        <line x1="{pad}" y1="{height - pad}" x2="{width - pad}" y2="{pad}" stroke="#5f6368" stroke-dasharray="4 4" />
        {"".join(dots)}
      </svg>
    </div>
    <div class="panel">
      <h3>Residual Distribution (Actual - Predicted)</h3>
      <svg width="{width}" height="{height}" viewBox="0 0 {width} {height}">
        <rect x="{pad}" y="{pad}" width="{width - 2 * pad}" height="{height - 2 * pad}" fill="#fafafa" stroke="#dadce0" />
        {"".join(bars)}
      </svg>
    </div>
  </div>
</body>
</html>
"""


def run_evaluate_gate(
    test_dataset_path: str,
    model_dir: str,
    residual_report_path: str,
    target_column: str,
    max_rmse: float,
    min_r2: float = 0.0,
    project_id: str = "",
    region: str = "",
    model_display_name: str = "",
    experiment_name: str = "",
    run_name: str = "",
    compare_with_champion: bool = True,
) -> dict[str, Any]:
    """Score the trained pipeline on test_dataset, write HTML report, and decide promotion."""
    test_df = pd.read_parquet(test_dataset_path)
    y_true = test_df[target_column].astype(float).to_numpy()
    x_test = test_df.drop(columns=[target_column])

    model_path = Path(model_dir)
    model_file = model_path / "model.joblib" if model_path.is_dir() else model_path
    pipeline = joblib.load(model_file)

    y_pred = np.asarray(pipeline.predict(x_test), dtype=float)
    rmse = float(root_mean_squared_error(y_true, y_pred))
    mae = float(mean_absolute_error(y_true, y_pred))
    r2 = float(r2_score(y_true, y_pred))

    champion_rmse = (
        _lookup_champion_rmse(project_id, region, model_display_name)
        if compare_with_champion
        else None
    )

    reasons: list[str] = []
    promote_bool = True
    if rmse > max_rmse:
        promote_bool = False
        reasons.append(f"RMSE {rmse:.2f} exceeded max_rmse gate {max_rmse:.2f}")
    if r2 < min_r2:
        promote_bool = False
        reasons.append(f"R2 {r2:.4f} below min_r2 gate {min_r2:.4f}")
    if champion_rmse is not None and rmse > champion_rmse * 1.05:
        promote_bool = False
        reasons.append(
            f"RMSE {rmse:.2f} regressed >5% vs @champion RMSE {champion_rmse:.2f}"
        )

    if promote_bool:
        reason = (
            f"Passed gate (RMSE={rmse:.2f} <= {max_rmse:.2f}, R2={r2:.4f} >= {min_r2:.4f})"
        )
    else:
        reason = "; ".join(reasons)

    report_html = _render_residual_html(
        y_true=y_true,
        y_pred=y_pred,
        rmse=rmse,
        mae=mae,
        r2=r2,
        max_rmse=max_rmse,
        champion_rmse=champion_rmse,
        promote=promote_bool,
        reason=reason,
        model_display_name=model_display_name,
    )
    report_out = Path(residual_report_path)
    report_out.parent.mkdir(parents=True, exist_ok=True)
    report_out.write_text(report_html, encoding="utf-8")

    if project_id and region and experiment_name:
        try:
            from google.cloud import aiplatform

            safe_run = (run_name or "eval-run").lower().replace("_", "-")
            aiplatform.init(
                project=project_id,
                location=region,
                experiment=experiment_name,
            )
            try:
                run_ctx = aiplatform.start_run(run=safe_run, resume=True)
            except Exception:
                run_ctx = aiplatform.start_run(run=safe_run, resume=False)
            with run_ctx:
                aiplatform.log_metrics(
                    {
                        "test_rmse": round(rmse, 4),
                        "test_mae": round(mae, 4),
                        "test_r2": round(r2, 4),
                        "gate_passed": 1.0 if promote_bool else 0.0,
                    }
                )
        except Exception as exc:
            logger.warning("Vertex AI Experiments eval logging skipped: %s", exc)

        log_to_mlflow(
            experiment_name=experiment_name,
            run_name=(run_name or "eval-run").lower().replace("_", "-"),
            params={"max_rmse_gate": float(max_rmse), "min_r2_gate": float(min_r2)},
            metrics={
                "test_rmse": round(rmse, 4),
                "test_mae": round(mae, 4),
                "test_r2": round(r2, 4),
                "gate_passed": 1.0 if promote_bool else 0.0,
            },
            tags={"promote": "true" if promote_bool else "false"},
        )

    return {
        "rmse": rmse,
        "mae": mae,
        "r2": r2,
        "champion_rmse": float(champion_rmse) if champion_rmse is not None else -1.0,
        "promote": "true" if promote_bool else "false",
        "reason": reason,
    }


def run_log_rejection(
    model_display_name: str,
    rmse: float,
    max_rmse: float,
    r2: float,
    reason: str,
) -> str:
    """Emit an auditable rejection summary when a candidate fails the evaluation gate."""
    summary = (
        f"REJECTED candidate '{model_display_name}': "
        f"RMSE={rmse:.2f} (max_rmse={max_rmse:.2f}), R2={r2:.4f}. Reason: {reason}"
    )
    logger.warning(summary)
    return summary


@kfp_component(base_image=DEFAULT_COMPONENT_BASE_IMAGE)
def evaluate_gate_op(
    test_dataset: Input[Dataset],
    model_artifact: Input[Model],
    eval_metrics: Output[Metrics],
    residual_report: Output[HTML],
    target_column: str,
    max_rmse: float,
    min_r2: float = 0.0,
    project_id: str = "",
    region: str = "",
    model_display_name: str = "",
    experiment_name: str = "",
    run_name: str = "",
) -> NamedTuple(
    "EvalOutputs",
    [
        ("rmse", float),
        ("mae", float),
        ("r2", float),
        ("champion_rmse", float),
        ("promote", str),
        ("reason", str),
    ],
):
    from collections import namedtuple

    from components.evaluate_gate import run_evaluate_gate

    result = run_evaluate_gate(
        test_dataset_path=test_dataset.path,
        model_dir=model_artifact.path,
        residual_report_path=residual_report.path,
        target_column=target_column,
        max_rmse=max_rmse,
        min_r2=min_r2,
        project_id=project_id,
        region=region,
        model_display_name=model_display_name,
        experiment_name=experiment_name,
        run_name=run_name,
    )

    eval_metrics.log_metric("test_rmse", round(result["rmse"], 4))
    eval_metrics.log_metric("test_mae", round(result["mae"], 4))
    eval_metrics.log_metric("test_r2", round(result["r2"], 4))
    eval_metrics.log_metric("max_rmse_gate", float(max_rmse))
    eval_metrics.log_metric("gate_passed", 1.0 if result["promote"] == "true" else 0.0)

    Outputs = namedtuple(
        "EvalOutputs",
        ["rmse", "mae", "r2", "champion_rmse", "promote", "reason"],
    )
    return Outputs(
        rmse=result["rmse"],
        mae=result["mae"],
        r2=result["r2"],
        champion_rmse=result["champion_rmse"],
        promote=result["promote"],
        reason=result["reason"],
    )


@kfp_component(base_image=DEFAULT_COMPONENT_BASE_IMAGE)
def log_rejection_op(
    model_display_name: str,
    rmse: float,
    max_rmse: float,
    r2: float,
    reason: str,
) -> str:
    from components.evaluate_gate import run_log_rejection

    return run_log_rejection(
        model_display_name=model_display_name,
        rmse=rmse,
        max_rmse=max_rmse,
        r2=r2,
        reason=reason,
    )

#!/usr/bin/env python3
"""Generate self-contained interactive MLOps demo walkthrough HTML (v2)."""

from __future__ import annotations

import html as html_lib
from pathlib import Path

DOCS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = DOCS_DIR.parent
WORKSPACE_ROOT = PROJECT_ROOT.parent
HTML_OUT = DOCS_DIR / "demo_walkthrough_v2.html"
SYMLINK_OUT = WORKSPACE_ROOT / "demo_walkthrough_v2.html"

PROJECT_ID = "sandbox-401718"
PROJECT_NUM = "757654702990"
REGION = "us-central1"
GITHUB_REPO = "behardja/vertex-mlops-maturity"

URLS = {
    "github_repo": f"https://github.com/{GITHUB_REPO}",
    "github_compare": f"https://github.com/{GITHUB_REPO}/compare/prod...stage?expand=1",
    "github_actions": f"https://github.com/{GITHUB_REPO}/actions",
    "github_stage": f"https://github.com/{GITHUB_REPO}/tree/stage",
    "github_prod": f"https://github.com/{GITHUB_REPO}/tree/prod",
    "pipelines_list": f"https://console.cloud.google.com/vertex-ai/pipelines/runs?project={PROJECT_ID}",
    "run_v1": f"https://console.cloud.google.com/vertex-ai/locations/{REGION}/pipelines/runs/v1-champion-baseline?project={PROJECT_ID}",
    "run_v2": f"https://console.cloud.google.com/vertex-ai/locations/{REGION}/pipelines/runs/v2-challenger-tuned?project={PROJECT_ID}",
    "run_v3": f"https://console.cloud.google.com/vertex-ai/locations/{REGION}/pipelines/runs/v3-rejected-candidate?project={PROJECT_ID}",
    "experiments": f"https://console.cloud.google.com/vertex-ai/experiments/locations/{REGION}/experiments/housing-price-predictor-exp/runs?project={PROJECT_ID}",
    "registry": f"https://console.cloud.google.com/vertex-ai/models/locations/{REGION}/models/2697507192969363456/versions?project={PROJECT_ID}",
    "endpoint": f"https://console.cloud.google.com/vertex-ai/online-prediction/locations/{REGION}/endpoints/5472784492638765056?project={PROJECT_ID}",
    "monitoring": f"https://console.cloud.google.com/vertex-ai/model-monitoring/locations/{REGION}/model-monitors/2141773884116959232?project={PROJECT_ID}",
    "metadata": f"https://console.cloud.google.com/vertex-ai/metadata?project={PROJECT_ID}",
    "ar_docker": f"https://console.cloud.google.com/artifacts/docker/{PROJECT_ID}/{REGION}/mlops-containers?project={PROJECT_ID}",
    "ar_kfp": f"https://console.cloud.google.com/artifacts/kfp/{PROJECT_ID}/{REGION}/mlops-pipelines?project={PROJECT_ID}",
    "bq": f"https://console.cloud.google.com/bigquery?project={PROJECT_ID}&ws=!1m4!1m3!3m2!1s{PROJECT_ID}!2smlops_demo",
    "cloud_run": f"https://console.cloud.google.com/run/detail/{REGION}/housing-ct-trigger/metrics?project={PROJECT_ID}",
}


def _esc(text: str) -> str:
    return html_lib.escape(text, quote=True)


CSS = """
:root {
  --bg: #f8fafc; --card: #ffffff; --ink: #0f172a; --muted: #475569;
  --line: #e2e8f0; --brand: #1d4ed8; --brand-soft: #eff6ff;
  --accent: #ea580c; --accent-soft: #fff7ed; --ok: #15803d; --ok-soft: #f0fdf4;
  --warn: #b45309; --warn-soft: #fffbeb; --err: #b91c1c; --err-soft: #fef2f2;
  --code-bg: #0f172a; --code-ink: #f8fafc;
}
* { box-sizing: border-box; }
body {
  margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  background: var(--bg); color: var(--ink); line-height: 1.5;
}
.topbar {
  position: sticky; top: 0; z-index: 100; background: rgba(15, 23, 42, 0.96);
  color: #fff; padding: 10px 20px; display: flex; flex-wrap: wrap;
  align-items: center; justify-content: space-between; gap: 10px;
  border-bottom: 1px solid #334155; backdrop-filter: blur(8px);
}
.topbar-brand { font-weight: 700; font-size: 14px; letter-spacing: 0.02em; }
.topbar-nav { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.nav-pill, .ctrl-btn {
  color: #e2e8f0; text-decoration: none; font-size: 12px; font-weight: 600;
  padding: 5px 10px; border-radius: 999px; background: #1e293b;
  border: 1px solid #334155; cursor: pointer;
}
.nav-pill:hover, .ctrl-btn:hover { background: #334155; color: #fff; }
.ctrl-btn.primary { background: var(--brand); border-color: #3b82f6; color: #fff; }
.container { max-width: 1360px; margin: 0 auto; padding: 20px; }
.hero {
  background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
  color: #fff; border-radius: 14px; padding: 22px 26px; margin-bottom: 18px;
}
.hero h1 { margin: 0 0 6px; font-size: 24px; }
.hero p { margin: 0 0 12px; color: #cbd5e1; font-size: 14px; }
.pill-row { display: flex; flex-wrap: wrap; gap: 8px; }
.meta-pill {
  font-size: 12px; padding: 4px 10px; border-radius: 999px;
  background: rgba(255,255,255,0.12); color: #f8fafc; font-weight: 600;
}
.meta-pill.live { background: #166534; color: #dcfce7; }
details.sec-fold, details.slide-fold {
  background: var(--card); border: 1px solid var(--line); border-radius: 12px;
  margin-bottom: 14px; box-shadow: 0 1px 2px rgba(15,23,42,0.04); overflow: hidden;
}
details.sec-fold > summary, details.slide-fold > summary {
  list-style: none; cursor: pointer; padding: 14px 18px; display: flex;
  align-items: center; justify-content: space-between; gap: 12px;
  background: #f8fafc; border-bottom: 1px solid transparent; user-select: none;
}
details.sec-fold[open] > summary, details.slide-fold[open] > summary {
  border-bottom-color: var(--line);
}
details > summary::-webkit-details-marker { display: none; }
.sum-left { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.step-badge {
  font-size: 11px; font-weight: 800; padding: 3px 9px; border-radius: 6px;
  background: var(--brand); color: #fff; letter-spacing: 0.04em; text-transform: uppercase;
}
.step-badge.vis { background: var(--accent); }
.step-badge.neutral { background: #334155; }
.sum-title { font-weight: 700; font-size: 16px; color: var(--ink); }
.sum-sub { font-size: 12px; color: var(--muted); font-weight: 500; }
.sec-body { padding: 18px; }
.say-box {
  background: var(--brand-soft); border-left: 4px solid var(--brand);
  padding: 11px 14px; border-radius: 8px; margin-bottom: 12px; font-size: 14px;
}
.say-tag {
  display: inline-block; font-size: 10px; font-weight: 800; background: var(--brand);
  color: #fff; padding: 2px 6px; border-radius: 4px; margin-right: 8px; vertical-align: middle;
}
.why-note {
  background: var(--warn-soft); border-left: 4px solid var(--warn);
  padding: 9px 13px; border-radius: 8px; margin-bottom: 12px; font-size: 13px; color: #78350f;
}
.flow-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 14px 0; }
.flow-box {
  border: 1px solid var(--line); border-radius: 10px; padding: 12px; background: #f8fafc;
}
.flow-box strong { display: block; font-size: 13px; margin-bottom: 4px; color: var(--brand); }
.flow-box span { font-size: 12px; color: var(--muted); }
.io-grid { display: grid; grid-template-columns: 1fr 0.85fr 1fr; gap: 14px; margin-top: 12px; }
.io-col { border: 1px solid var(--line); border-radius: 10px; padding: 14px; background: #f8fafc; }
.io-col h4 { margin: 0 0 8px; font-size: 13px; text-transform: uppercase; color: var(--brand); }
.io-col ul { margin: 0; padding-left: 18px; font-size: 13px; }
.io-col li { margin-bottom: 6px; }
.cmd-card {
  border: 1px solid var(--line); border-radius: 10px; margin-bottom: 12px; overflow: hidden;
}
.cmd-head {
  background: #f1f5f9; padding: 8px 14px; display: flex; justify-content: space-between;
  align-items: center; font-size: 13px; font-weight: 700;
}
.copy-btn {
  background: var(--brand); color: #fff; border: none; border-radius: 6px;
  padding: 4px 10px; font-size: 12px; font-weight: 600; cursor: pointer;
}
pre.cmd-pre {
  margin: 0; padding: 12px 14px; background: var(--code-bg); color: var(--code-ink);
  font-size: 12.5px; overflow-x: auto; font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
}
.btn-row { display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0; }
.console-link {
  display: inline-flex; align-items: center; gap: 5px; text-decoration: none;
  font-size: 12.5px; font-weight: 600; padding: 7px 12px; border-radius: 8px;
  background: var(--brand); color: #fff;
}
.console-link.secondary { background: #e2e8f0; color: #0f172a; }
.console-link:hover { opacity: 0.92; }
.slide-grid { display: grid; grid-template-columns: 1.35fr 1fr; gap: 18px; align-items: start; }
.schematic-box {
  background: #0f172a; color: #f8fafc; border-radius: 10px; padding: 14px;
  border: 1px solid #334155;
}
.callout-list { display: flex; flex-direction: column; gap: 10px; }
.callout-card {
  border: 1px solid var(--line); border-left: 4px solid var(--accent);
  border-radius: 8px; padding: 10px 12px; background: #fff; font-size: 13px;
}
.badge-num {
  display: inline-flex; width: 22px; height: 22px; border-radius: 50%;
  background: var(--accent); color: #fff; font-weight: 800; font-size: 12px;
  align-items: center; justify-content: center; margin-right: 7px;
}
.blurb-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
.blurb-card { border: 1px solid var(--line); border-radius: 8px; padding: 10px 12px; background: #f8fafc; font-size: 13px; }
table.data-table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 8px; }
table.data-table th, table.data-table td { border: 1px solid var(--line); padding: 8px 10px; text-align: left; }
table.data-table th { background: #f1f5f9; font-weight: 700; }
#toast {
  position: fixed; bottom: 20px; right: 20px; background: #0f172a; color: #fff;
  padding: 10px 16px; border-radius: 8px; font-size: 13px; font-weight: 600;
  opacity: 0; pointer-events: none; transition: opacity 0.2s; z-index: 200;
}
#toast.show { opacity: 1; }
@media (max-width: 980px) { .flow-grid, .io-grid, .slide-grid, .blurb-grid { grid-template-columns: 1fr; } }
"""

BLURBS_10 = [
    ("Vertex AI Pipelines", "Serverless KFP v2 DAG orchestration with automatic step caching and container isolation.", "#slide-pipelines", URLS["pipelines_list"]),
    ("Artifact Registry (KFP & Docker)", "Immutable SHA-versioned pipeline templates and training/serving containers.", "#slide-pipelines", URLS["ar_kfp"]),
    ("ML Metadata & Lineage", "Automatic artifact provenance graph tracing raw data splits to deployed model versions.", "#slide-lineage", URLS["metadata"]),
    ("Vertex AI Experiments", "Side-by-side hyperparameter and metric tracking (RMSE, MAE, R2) with zero tracking-server upkeep.", "#slide-experiments", URLS["experiments"]),
    ("Champion / Challenger Gate (dsl.If)", "Automated quality gate blocking underperforming models before registry or deployment.", "#slide-eval-gate", URLS["run_v3"]),
    ("Vertex AI Model Registry", "Central governance hub managing model versions and mutable @champion / @challenger aliases.", "#slide-registry", URLS["registry"]),
    ("Online Endpoints (Canary Split)", "Low-latency HTTP serving (/predict) with 90/10 canary traffic splitting and autoscaling.", "#slide-serving", URLS["endpoint"]),
    ("Serverless Batch Prediction", "High-throughput batch scoring from the exact same registered @champion model artifact.", "#slide-serving", URLS["registry"]),
    ("Model Monitoring v2", "Continuous feature drift, training-serving skew, and attribution monitoring on BigQuery prediction logs.", "#slide-monitoring", URLS["monitoring"]),
    ("Continuous Training (CT Loop)", "Event-driven Pub/Sub + Cloud Run auto-retraining when drift alerts fire (plus Cloud Composer hook).", "#slide-monitoring", URLS["cloud_run"]),
]

VISUALS = [
    {
        "letter": "A",
        "id": "slide-pipelines",
        "title": "Vertex AI Pipelines — 7-Step KFP v2 DAG (v1, v2 Cache Hit, v3 Rejected)",
        "primary_label": "Open Pipelines Runs",
        "primary_url": URLS["pipelines_list"],
        "extra_links": [
            ("Run #1 v1-champion-baseline", URLS["run_v1"]),
            ("Run #2 v2-challenger-tuned (Cache Hit)", URLS["run_v2"]),
            ("Run #3 v3-rejected-candidate (dsl.Else)", URLS["run_v3"]),
            ("AR KFP Templates", URLS["ar_kfp"]),
        ],
        "say": "Every pull request compiles our 7-step KFP v2 pipeline into Artifact Registry and runs it serverlessly on Vertex AI Pipelines—automatically caching unchanged data steps and gating deployment on holdout RMSE.",
        "why": "Why green Cache Hits on v2 & skipped branch on v3? Deliberate: v2-challenger-tuned reuses the exact v2026.12 snapshot so Steps 1 & 2 return instant green CACHED hits, while v3-rejected-candidate sets an impossible max_rmse=5000.0 so Step 4 routes to dsl.Else (5b. Log Quality Gate Rejection) without touching prod.",
        "svg": """
        <svg viewBox="0 0 640 270" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg">
          <rect width="640" height="270" rx="8" fill="#0f172a"/>
          <text x="16" y="24" fill="#94a3b8" font-size="11" font-weight="700">VERTEX AI PIPELINES · KFP v2 DAG (us-central1 · sha256:c90e358a)</text>
          <rect x="16" y="38" width="135" height="46" rx="6" fill="#064e3b" stroke="#10b981" stroke-width="2"/>
          <text x="26" y="58" fill="#ecfdf5" font-size="11" font-weight="700">1. Ingest Data</text>
          <text x="26" y="74" fill="#6ee7b7" font-size="10">✓ CACHED (v2 &amp; v3)</text>
          <circle cx="145" cy="44" r="10" fill="#ea580c"/><text x="142" y="48" fill="#fff" font-size="11" font-weight="800">2</text>
          <rect x="172" y="38" width="150" height="46" rx="6" fill="#064e3b" stroke="#10b981" stroke-width="2"/>
          <text x="182" y="58" fill="#ecfdf5" font-size="11" font-weight="700">2. Validate &amp; Split</text>
          <text x="182" y="74" fill="#6ee7b7" font-size="10">✓ CACHED · Pandera + BQ</text>
          <rect x="344" y="38" width="135" height="46" rx="6" fill="#1e293b" stroke="#3b82f6" stroke-width="2"/>
          <text x="354" y="58" fill="#f8fafc" font-size="11" font-weight="700">3. Train Model</text>
          <text x="354" y="74" fill="#93c5fd" font-size="10">sklearn Pipeline + Exp</text>
          <circle cx="473" cy="44" r="10" fill="#ea580c"/><text x="470" y="48" fill="#fff" font-size="11" font-weight="800">1</text>
          <rect x="498" y="38" width="126" height="46" rx="6" fill="#1e293b" stroke="#f59e0b" stroke-width="2"/>
          <text x="508" y="58" fill="#f8fafc" font-size="11" font-weight="700">4. Evaluate Gate</text>
          <text x="508" y="74" fill="#fcd34d" font-size="10">RMSE &lt;= max_rmse?</text>
          <rect x="24" y="120" width="380" height="62" rx="6" fill="#052e16" stroke="#22c55e" stroke-width="2"/>
          <text x="36" y="142" fill="#86efac" font-size="11" font-weight="700">dsl.If (promote == "true") · v1-champion &amp; v2-challenger</text>
          <text x="36" y="162" fill="#dcfce7" font-size="11">5. Register Model ➔ 6. Deploy 90/10 Canary ➔ 7. Configure Monitor v2</text>
          <circle cx="394" cy="128" r="10" fill="#ea580c"/><text x="391" y="132" fill="#fff" font-size="11" font-weight="800">3</text>
          <rect x="424" y="120" width="200" height="62" rx="6" fill="#450a0a" stroke="#ef4444" stroke-width="2"/>
          <text x="434" y="142" fill="#fca5a5" font-size="11" font-weight="700">dsl.Else (promote == "false")</text>
          <text x="434" y="162" fill="#fecaca" font-size="10.5">5b. Log Gate Rejection (v3)</text>
          <circle cx="614" cy="128" r="10" fill="#ea580c"/><text x="611" y="132" fill="#fff" font-size="11" font-weight="800">4</text>
          <rect x="24" y="202" width="600" height="52" rx="6" fill="#1e293b" stroke="#475569"/>
          <text x="36" y="222" fill="#e2e8f0" font-size="11" font-weight="700">Live Completed Runs in sandbox-401718 (us-central1):</text>
          <text x="36" y="240" fill="#cbd5e1" font-size="11">• v1-champion-baseline (RMSE 23,444)   • v2-challenger-tuned (CACHED Steps 1–2, RMSE 23,631)   • v3-rejected-candidate (dsl.Else)</text>
        </svg>
        """,
        "callouts": [
            ("A.1 · Serverless Container Isolation", "Each step runs in our SHA-pinned mlops-components image (sha256:b263cb95...) compiled into Artifact Registry KFP repo mlops-pipelines."),
            ("A.2 · Execution Caching on Data Steps", "In v2-challenger-tuned, Steps 1 & 2 show green CACHED badges because source_uri and data_snapshot_id=v2026.12 did not change—only Steps 3–7 re-run."),
            ("A.3 · dsl.If Promotion Path (v1 & v2)", "When holdout RMSE beats max_rmse (23,444.61 <= 45,000), KFP executes Steps 5, 6, and 7 to register, canary-deploy, and wire Model Monitoring v2."),
            ("A.4 · dsl.Else Safe Rejection (v3)", "In v3-rejected-candidate (max_rmse=5,000), Step 4 outputs promote='false' and routes to 5b. Log Quality Gate Rejection—leaving production untouched."),
        ],
    },
    {
        "letter": "B",
        "id": "slide-lineage",
        "title": "Vertex ML Metadata — Automatic Artifact Lineage Graph",
        "primary_label": "Open ML Metadata Lineage",
        "primary_url": URLS["metadata"],
        "extra_links": [("BigQuery Baseline & Logs", URLS["bq"])],
        "say": "Every KFP v2 Input[Dataset] and Output[Model] parameter is tracked automatically in Vertex ML Metadata—giving compliance teams end-to-end provenance from raw CSV/BigQuery snapshot to deployed endpoint without writing tracking code.",
        "why": "Why bundle preprocessing inside model.joblib? Bundling ColumnTransformer + HistGradientBoostingRegressor inside a single sklearn.pipeline.Pipeline guarantees zero training-serving feature skew.",
        "svg": """
        <svg viewBox="0 0 640 190" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg">
          <rect width="640" height="190" rx="8" fill="#0f172a"/>
          <text x="16" y="24" fill="#94a3b8" font-size="11" font-weight="700">VERTEX ML METADATA · ARTIFACT PROVENANCE GRAPH</text>
          <rect x="16" y="55" width="130" height="75" rx="6" fill="#1e293b" stroke="#38bdf8" stroke-width="2"/>
          <text x="26" y="80" fill="#e0f2fe" font-size="11" font-weight="700">raw_dataset</text>
          <text x="26" y="98" fill="#7dd3fc" font-size="10">v2026.12 CSV / BQ</text>
          <text x="26" y="114" fill="#7dd3fc" font-size="10">+ housing_baseline</text>
          <circle cx="138" cy="63" r="10" fill="#ea580c"/><text x="135" y="67" fill="#fff" font-size="11" font-weight="800">1</text>
          <rect x="176" y="55" width="135" height="75" rx="6" fill="#1e293b" stroke="#38bdf8" stroke-width="2"/>
          <text x="186" y="80" fill="#e0f2fe" font-size="11" font-weight="700">train / test_dataset</text>
          <text x="186" y="98" fill="#7dd3fc" font-size="10">Leak-free split</text>
          <text x="186" y="114" fill="#7dd3fc" font-size="10">200 train / 50 test</text>
          <rect x="340" y="55" width="140" height="75" rx="6" fill="#064e3b" stroke="#10b981" stroke-width="2"/>
          <text x="350" y="80" fill="#ecfdf5" font-size="11" font-weight="700">model_artifact</text>
          <text x="350" y="98" fill="#6ee7b7" font-size="10">model.joblib bundle</text>
          <text x="350" y="114" fill="#6ee7b7" font-size="10">Prep + GBM unified</text>
          <circle cx="472" cy="63" r="10" fill="#ea580c"/><text x="469" y="67" fill="#fff" font-size="11" font-weight="800">2</text>
          <rect x="506" y="55" width="118" height="75" rx="6" fill="#1e293b" stroke="#a855f7" stroke-width="2"/>
          <text x="516" y="80" fill="#f3e8ff" font-size="11" font-weight="700">Registry v1/v2</text>
          <text x="516" y="98" fill="#d8b4fe" font-size="10">ID 2697507192969363456</text>
          <text x="516" y="114" fill="#d8b4fe" font-size="10">➔ Endpoint 90/10</text>
          <circle cx="616" cy="63" r="10" fill="#ea580c"/><text x="613" y="67" fill="#fff" font-size="11" font-weight="800">3</text>
        </svg>
        """,
        "callouts": [
            ("B.1 · Dataset Snapshot & BQ Baseline", "validate_split.py validates the 250-row snapshot with Pandera, splits train/test BEFORE fitting imputers, and writes 200 baseline rows to sandbox-401718.mlops_demo.housing_baseline."),
            ("B.2 · Skew-Free Bundled Pipeline (model.joblib)", "train_model.py fits ColumnTransformer (median/most_frequent imputation + scaling/OHE) and HistGradientBoostingRegressor as a single artifact."),
            ("B.3 · Full Audit Trail to Model Registry", "Clicking any node in Vertex ML Metadata traces model 2697507192969363456 back to the exact git_sha, hyperparameters, and training split."),
        ],
    },
    {
        "letter": "C",
        "id": "slide-eval-gate",
        "title": "Evaluate & Champion Gate — Holdout Metrics & Interactive HTML Residual Report",
        "primary_label": "Open v2-challenger Evaluation Step",
        "primary_url": URLS["run_v2"],
        "extra_links": [("Open Rejected v3 Run", URLS["run_v3"])],
        "say": "Step 4 evaluates the candidate on the untouched holdout split, renders an interactive SVG Actual-vs-Predicted and Residual HTML report right inside the Vertex Pipeline UI, and compares against both the static threshold and the live @champion.",
        "why": "Why did v3 fail the gate even with R2=0.9250? Deliberate: we passed max_rmse=5000.0 on v3-rejected-candidate to prove the quality gate deterministically blocks promotion whenever a threshold or champion check fails.",
        "svg": """
        <svg viewBox="0 0 640 190" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg">
          <rect width="640" height="190" rx="8" fill="#0f172a"/>
          <text x="16" y="24" fill="#94a3b8" font-size="11" font-weight="700">STEP 4 · EVALUATE_GATE_OP METRICS &amp; OUTPUT[HTML] RESIDUAL REPORT</text>
          <rect x="16" y="42" width="290" height="130" rx="6" fill="#1e293b" stroke="#3b82f6" stroke-width="2"/>
          <text x="28" y="66" fill="#f8fafc" font-size="12" font-weight="700">Holdout Evaluation Metrics (n=50)</text>
          <text x="28" y="90" fill="#86efac" font-size="11">• v1 (@champion): RMSE = 23,444.61 | R² = 0.9250</text>
          <text x="28" y="110" fill="#93c5fd" font-size="11">• v2 (@challenger): RMSE = 23,631.92 | R² = 0.9238</text>
          <text x="28" y="130" fill="#fca5a5" font-size="11">• v3 (rejected): RMSE = 23,444.61 &gt; gate 5,000</text>
          <text x="28" y="154" fill="#cbd5e1" font-size="10.5">Production Gate: max_rmse &lt;= 45,000.0</text>
          <circle cx="294" cy="52" r="10" fill="#ea580c"/><text x="291" y="56" fill="#fff" font-size="11" font-weight="800">1</text>
          <rect x="324" y="42" width="300" height="130" rx="6" fill="#1e293b" stroke="#10b981" stroke-width="2"/>
          <text x="336" y="66" fill="#f8fafc" font-size="12" font-weight="700">Output[HTML] · residual_report.html</text>
          <line x1="346" y1="150" x2="460" y2="80" stroke="#22c55e" stroke-width="2" stroke-dasharray="4 2"/>
          <circle cx="365" cy="138" r="3" fill="#38bdf8"/><circle cx="390" cy="122" r="3" fill="#38bdf8"/>
          <circle cx="415" cy="108" r="3" fill="#38bdf8"/><circle cx="442" cy="92" r="3" fill="#38bdf8"/>
          <text x="475" y="102" fill="#dcfce7" font-size="10.5">Actual vs Predicted</text>
          <text x="475" y="120" fill="#dcfce7" font-size="10.5">+ Residual Histogram</text>
          <text x="475" y="144" fill="#6ee7b7" font-size="10.5">promote = "true" | "false"</text>
          <circle cx="612" cy="52" r="10" fill="#ea580c"/><text x="609" y="56" fill="#fff" font-size="11" font-weight="800">2</text>
        </svg>
        """,
        "callouts": [
            ("C.1 · Dual-Threshold Quality Gate", "evaluate_gate.py checks both the absolute business ceiling (max_rmse=45,000) and compares against any existing @champion in Vertex Model Registry."),
            ("C.2 · Interactive Output[HTML] Residual Diagnostic", "Writes a self-contained SVG Actual-vs-Predicted scatter plot and residual error table directly to KFP's Output[HTML] artifact viewer."),
        ],
    },
]

VISUALS.extend([
    {
        "letter": "D",
        "id": "slide-experiments",
        "title": "Vertex AI Experiments — Side-by-Side Run Tracking (housing-price-predictor-exp)",
        "primary_label": "Open Vertex AI Experiments",
        "primary_url": URLS["experiments"],
        "extra_links": [],
        "say": "Every pipeline training step logs its hyperparameters and holdout metrics directly into Vertex AI Experiments—giving data scientists side-by-side run comparisons with zero MLflow tracking servers to patch or maintain.",
        "why": "What if a team already uses MLflow? Our train_model.py supports an optional MLFLOW_TRACKING_URI bridge alongside native Vertex AI Experiments so teams migrate with zero code rewrite.",
        "svg": """
        <svg viewBox="0 0 640 190" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg">
          <rect width="640" height="190" rx="8" fill="#0f172a"/>
          <text x="16" y="24" fill="#94a3b8" font-size="11" font-weight="700">VERTEX AI EXPERIMENTS · housing-price-predictor-exp (us-central1)</text>
          <rect x="16" y="38" width="608" height="136" rx="6" fill="#1e293b" stroke="#3b82f6" stroke-width="1.5"/>
          <text x="28" y="62" fill="#93c5fd" font-size="11" font-weight="700">Run Name                   Status     max_iter  max_depth  train_rmse  test_rmse   test_r2</text>
          <line x1="24" y1="70" x2="616" y2="70" stroke="#334155"/>
          <text x="28" y="92" fill="#86efac" font-size="11">v1-champion-baseline       COMPLETE   200       6          14,225.36   23,444.61   0.9250</text>
          <text x="28" y="116" fill="#e0f2fe" font-size="11">v2-challenger-tuned        COMPLETE   250       7          12,870.70   23,631.92   0.9238</text>
          <text x="28" y="140" fill="#fca5a5" font-size="11">v3-rejected-candidate      COMPLETE   200       6          14,225.36   23,444.61   0.9250 (gate=0)</text>
          <circle cx="195" cy="52" r="10" fill="#ea580c"/><text x="192" y="56" fill="#fff" font-size="11" font-weight="800">1</text>
          <circle cx="485" cy="52" r="10" fill="#ea580c"/><text x="482" y="56" fill="#fff" font-size="11" font-weight="800">2</text>
          <circle cx="608" cy="154" r="10" fill="#ea580c"/><text x="605" y="158" fill="#fff" font-size="11" font-weight="800">3</text>
        </svg>
        """,
        "callouts": [
            ("D.1 · Live Run Comparison Table", "All 3 runs (v1-champion-baseline, v2-challenger-tuned, v3-rejected-candidate) are persisted in housing-price-predictor-exp with status COMPLETE."),
            ("D.2 · Overfitting & Generalization Visibility", "Comparing v1 (max_depth=6, test_rmse=23,444.61) vs v2 (max_depth=7, train_rmse=12,870.70, test_rmse=23,631.92) immediately shows deeper trees slightly overfit the 200-row split."),
            ("D.3 · Zero-Ops MLflow Replacement + Bridge", "Replaces self-hosted MLflow databases with managed IAM-governed Vertex AI Experiments while keeping an optional MLFLOW_TRACKING_URI hook."),
        ],
    },
    {
        "letter": "E",
        "id": "slide-registry",
        "title": "Vertex AI Model Registry — Version Governance & Aliases (ID 2697507192969363456)",
        "primary_label": "Open Model Registry (2697507192969363456)",
        "primary_url": URLS["registry"],
        "extra_links": [("Open AR Docker Images", URLS["ar_docker"])],
        "say": "Approved models register as new versions under a single parent model in Vertex AI Model Registry—using mutable aliases like @champion and @challenger so downstream endpoints and batch jobs never hardcode version numbers.",
        "why": "Does Model Registry lock you into Vertex training? No—Vertex Model Registry is an open governance hub that accepts artifacts trained in Databricks, Dataproc Spark, Ray, BigQuery ML, or custom containers.",
        "svg": """
        <svg viewBox="0 0 640 190" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg">
          <rect width="640" height="190" rx="8" fill="#0f172a"/>
          <text x="16" y="24" fill="#94a3b8" font-size="11" font-weight="700">VERTEX AI MODEL REGISTRY · housing-price-predictor (models/2697507192969363456)</text>
          <rect x="16" y="42" width="292" height="130" rx="6" fill="#052e16" stroke="#22c55e" stroke-width="2"/>
          <text x="28" y="66" fill="#86efac" font-size="12" font-weight="700">Version 1 · @champion</text>
          <text x="28" y="88" fill="#dcfce7" font-size="11">Aliases: ["champion"]</text>
          <text x="28" y="108" fill="#dcfce7" font-size="11">Metrics: RMSE = 23,444.61 | R² = 0.9250</text>
          <text x="28" y="128" fill="#dcfce7" font-size="11">Serving: mlops-serving:latest (/predict)</text>
          <text x="28" y="148" fill="#86efac" font-size="10.5">Live Endpoint Traffic: 90%</text>
          <circle cx="294" cy="52" r="10" fill="#ea580c"/><text x="291" y="56" fill="#fff" font-size="11" font-weight="800">1</text>
          <rect x="328" y="42" width="296" height="130" rx="6" fill="#1e293b" stroke="#38bdf8" stroke-width="2"/>
          <text x="340" y="66" fill="#7dd3fc" font-size="12" font-weight="700">Version 2 · @challenger</text>
          <text x="340" y="88" fill="#e0f2fe" font-size="11">Aliases: ["challenger", "sha-v2-chal", "default"]</text>
          <text x="340" y="108" fill="#e0f2fe" font-size="11">Metrics: RMSE = 23,631.92 | R² = 0.9238</text>
          <text x="340" y="128" fill="#e0f2fe" font-size="11">Lineage: git_sha = v2-chal</text>
          <text x="340" y="148" fill="#7dd3fc" font-size="10.5">Live Endpoint Traffic: 10% Canary</text>
          <circle cx="610" cy="52" r="10" fill="#ea580c"/><text x="607" y="56" fill="#fff" font-size="11" font-weight="800">2</text>
        </svg>
        """,
        "callouts": [
            ("E.1 · Single Parent Model (No Model Sprawl)", "register_model.py looks up parent model housing-price-predictor (2697507192969363456) and attaches new versions instead of creating disconnected model entries."),
            ("E.2 · Mutable Governance Aliases (@champion / @challenger)", "Version 1 holds @champion while Version 2 holds @challenger and sha-v2-chal; promote_champion.py swaps aliases atomically after canary validation."),
        ],
    },
    {
        "letter": "F",
        "id": "slide-serving",
        "title": "Vertex AI Online Endpoint (90/10 Canary Split, ID 5472784492638765056) & Batch Prediction",
        "primary_label": "Open Online Endpoint (5472784492638765056)",
        "primary_url": URLS["endpoint"],
        "extra_links": [("Open BigQuery Prediction Logs", URLS["bq"])],
        "say": "Step 6 deploys our challenger into housing-price-predictor-endpoint with a live 90% @champion / 10% @challenger traffic split and streams every request and response straight into BigQuery for drift monitoring.",
        "why": "Why decouple the serving container from model weights? Our FastAPI container (mlops-serving:latest) loads model.joblib dynamically from AIP_STORAGE_URI at startup—so one hardened container serves every model version and batch job.",
        "svg": """
        <svg viewBox="0 0 640 195" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg">
          <rect width="640" height="195" rx="8" fill="#0f172a"/>
          <text x="16" y="24" fill="#94a3b8" font-size="11" font-weight="700">VERTEX AI ENDPOINT · endpoints/5472784492638765056 (90/10 CANARY + BQ LOGGING)</text>
          <rect x="16" y="42" width="175" height="90" rx="6" fill="#1e293b" stroke="#3b82f6" stroke-width="2"/>
          <text x="26" y="66" fill="#f8fafc" font-size="11.5" font-weight="700">POST /predict</text>
          <text x="26" y="86" fill="#93c5fd" font-size="10.5">Raw JSON features</text>
          <text x="26" y="104" fill="#86efac" font-size="10.5">➔ $340,106.69</text>
          <circle cx="179" cy="52" r="10" fill="#ea580c"/><text x="176" y="56" fill="#fff" font-size="11" font-weight="800">1</text>
          <rect x="214" y="42" width="215" height="90" rx="6" fill="#052e16" stroke="#22c55e" stroke-width="2"/>
          <text x="226" y="64" fill="#86efac" font-size="11.5" font-weight="700">90% v1 (@champion)</text>
          <text x="226" y="82" fill="#dcfce7" font-size="10">Deployed ID: 3552269731425681408</text>
          <text x="226" y="102" fill="#7dd3fc" font-size="11.5" font-weight="700">10% v2 (@challenger)</text>
          <text x="226" y="118" fill="#e0f2fe" font-size="10">Deployed ID: 4329140667147091968</text>
          <circle cx="417" cy="52" r="10" fill="#ea580c"/><text x="414" y="56" fill="#fff" font-size="11" font-weight="800">2</text>
          <rect x="450" y="42" width="174" height="90" rx="6" fill="#1e293b" stroke="#a855f7" stroke-width="2"/>
          <text x="462" y="66" fill="#f3e8ff" font-size="11.5" font-weight="700">BigQuery Logs</text>
          <text x="462" y="86" fill="#d8b4fe" font-size="10">mlops_demo.</text>
          <text x="462" y="102" fill="#d8b4fe" font-size="10">housing_prediction_logs</text>
          <text x="462" y="118" fill="#86efac" font-size="10">65+ live rows logged</text>
          <circle cx="612" cy="52" r="10" fill="#ea580c"/><text x="609" y="56" fill="#fff" font-size="11" font-weight="800">3</text>
          <rect x="16" y="144" width="608" height="38" rx="6" fill="#1e293b" stroke="#475569"/>
          <text x="28" y="168" fill="#cbd5e1" font-size="11">4 · Serverless Batch Prediction (deployment/batch_predict.py): scores BigQuery / GCS tables using the exact same Registry version.</text>
          <circle cx="612" cy="163" r="10" fill="#ea580c"/><text x="609" y="167" fill="#fff" font-size="11" font-weight="800">4</text>
        </svg>
        """,
        "callouts": [
            ("F.1 · Decoupled FastAPI Serving Container", "serving/app.py exposes GET /health and POST /predict, loading the bundled sklearn pipeline from AIP_STORAGE_URI so raw domain JSON is scored with zero skew."),
            ("F.2 · Live 90 / 10 Canary Traffic Split", "Endpoint 5472784492638765056 routes 90% traffic to v1 (3552269731425681408) and 10% to v2 (4329140667147091968), verified with live prediction requests."),
            ("F.3 · Native BigQuery Request/Response Logging", "Every online prediction payload and response is captured automatically in sandbox-401718.mlops_demo.housing_prediction_logs."),
            ("F.4 · Unified Batch & Online Scoring", "deployment/batch_predict.py runs serverless batch jobs from the exact same Model Registry artifact—eliminating separate batch vs. real-time codebases."),
        ],
    },
    {
        "letter": "G",
        "id": "slide-monitoring",
        "title": "Vertex AI Model Monitoring v2 (ID 2141773884116959232) & Continuous Training Loop",
        "primary_label": "Open Model Monitoring v2 (2141773884116959232)",
        "primary_url": URLS["monitoring"],
        "extra_links": [("Open Cloud Run CT Service", URLS["cloud_run"])],
        "say": "Finally, Step 7 wires Vertex AI Model Monitoring v2 comparing live BigQuery prediction logs against our training baseline every 12 hours—and when feature drift exceeds threshold, Pub/Sub triggers our Cloud Run service to launch a fresh retraining pipeline automatically.",
        "why": "Why did simulate_drift.py trigger max_psi=8.2832? Deliberate: we injected 35 shifted luxury-housing requests (median_income * 1.85, sqft * 1.45) into the live endpoint so Model Monitoring v2 surfaces real feature drift.",
        "svg": """
        <svg viewBox="0 0 640 190" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg">
          <rect width="640" height="190" rx="8" fill="#0f172a"/>
          <text x="16" y="24" fill="#94a3b8" font-size="11" font-weight="700">CLOSED-LOOP CONTINUOUS TRAINING · MODEL MONITORING v2 ➔ PUB/SUB ➔ CLOUD RUN ➔ KFP</text>
          <rect x="16" y="45" width="185" height="90" rx="6" fill="#450a0a" stroke="#ef4444" stroke-width="2"/>
          <text x="26" y="68" fill="#fca5a5" font-size="11.5" font-weight="700">ModelMonitor v2</text>
          <text x="26" y="86" fill="#fecaca" font-size="10">ID: 2141773884116959232</text>
          <text x="26" y="102" fill="#fecaca" font-size="10">Job: 2202190948551622656</text>
          <text x="26" y="118" fill="#fca5a5" font-size="10" font-weight="700">Drift max_psi = 8.2832</text>
          <circle cx="189" cy="55" r="10" fill="#ea580c"/><text x="186" y="59" fill="#fff" font-size="11" font-weight="800">1</text>
          <rect x="222" y="45" width="185" height="90" rx="6" fill="#1e293b" stroke="#f59e0b" stroke-width="2"/>
          <text x="232" y="68" fill="#fcd34d" font-size="11.5" font-weight="700">12h Schedule &amp; Pub/Sub</text>
          <text x="232" y="86" fill="#fef3c7" font-size="10">Sched: 157109216492912640</text>
          <text x="232" y="102" fill="#fef3c7" font-size="10">cron: 0 */12 * * *</text>
          <text x="232" y="118" fill="#fcd34d" font-size="10">housing-price-predictor-retrain</text>
          <circle cx="395" cy="55" r="10" fill="#ea580c"/><text x="392" y="59" fill="#fff" font-size="11" font-weight="800">2</text>
          <rect x="428" y="45" width="196" height="90" rx="6" fill="#052e16" stroke="#22c55e" stroke-width="2"/>
          <text x="438" y="68" fill="#86efac" font-size="11.5" font-weight="700">Cloud Run CT Trigger</text>
          <text x="438" y="86" fill="#dcfce7" font-size="10">housing-ct-trigger (ACTIVE)</text>
          <text x="438" y="102" fill="#dcfce7" font-size="10">Submits KFP PipelineJob</text>
          <text x="438" y="118" fill="#86efac" font-size="10">+ Composer DAG Option</text>
          <circle cx="612" cy="55" r="10" fill="#ea580c"/><text x="609" y="59" fill="#fff" font-size="11" font-weight="800">3</text>
        </svg>
        """,
        "callouts": [
            ("G.1 · Training-Serving Skew & Feature Drift (v2)", "ModelMonitor 2141773884116959232 compares live BigQuery prediction logs against housing_baseline using Jensen-Shannon and L-infinity thresholds (0.3)."),
            ("G.2 · Automated 12-Hour Drift Audit Schedule", "Schedule 157109216492912640 (cron '0 */12 * * *') and audit job 2202190948551622656 evaluate recent prediction windows with configurable sampling."),
            ("G.3 · Event-Driven Retraining via Pub/Sub & Cloud Run", "Drift alerts publish to topic housing-price-predictor-retrain, pushing to Cloud Run service housing-ct-trigger to launch a fresh Vertex AI PipelineJob."),
            ("G.4 · Cloud Composer / Airflow Enterprise Hook", "For teams standardizing on Airflow across multi-cloud data pipelines, orchestration/composer_dag.py triggers the exact same KFP template via RunPipelineJobOperator."),
        ],
    },
])


def _render_visual_cards() -> str:
    parts: list[str] = []
    for idx, vis in enumerate(VISUALS, start=1):
        extra_html = "".join(
            f'<a class="console-link secondary" href="{_esc(u)}" target="_blank" rel="noopener">{_esc(lbl)} &#8599;</a>'
            for lbl, u in vis["extra_links"]
        )
        callouts_html = "".join(
            f'<div class="callout-card"><span class="badge-num">{i}</span>'
            f"<strong>{_esc(title)}:</strong> {_esc(body)}</div>"
            for i, (title, body) in enumerate(vis["callouts"], start=1)
        )
        parts.append(f"""
        <article id="{_esc(vis['id'])}">
          <details class="slide-fold" open>
            <summary>
              <span class="sum-left">
                <span class="step-badge vis">VISUAL {_esc(vis['letter'])}</span>
                <span class="sum-title">{_esc(vis['title'])}</span>
              </span>
              <span class="sum-sub">{idx} of {len(VISUALS)} &middot; Click to fold</span>
            </summary>
            <div class="sec-body">
              <div class="btn-row">
                <a class="console-link" href="{_esc(vis['primary_url'])}" target="_blank" rel="noopener">{_esc(vis['primary_label'])} &#8599;</a>
                {extra_html}
              </div>
              <div class="say-box"><span class="say-tag">SAY</span>&ldquo;{_esc(vis['say'])}&rdquo;</div>
              <div class="why-note"><em>{_esc(vis['why'])}</em></div>
              <div class="slide-grid">
                <div class="schematic-box">{vis['svg']}</div>
                <div class="callout-list">{callouts_html}</div>
              </div>
            </div>
          </details>
        </article>
        """)
    return "\n".join(parts)


def build_html() -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>Vertex AI MLOps Maturity — Live Presenter Walkthrough (v2)</title>
  <style>{CSS}</style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-brand">Vertex AI MLOps Maturity &middot; Live Walkthrough ({PROJECT_ID} / {REGION})</div>
    <nav class="topbar-nav">
      <a class="nav-pill" href="#sec-context">Context</a>
      <a class="nav-pill" href="#sec-prereq">Prereq</a>
      <a class="nav-pill" href="#sec-step1">Step 1</a>
      <a class="nav-pill" href="#sec-step2">Step 2</a>
      <a class="nav-pill" href="#sec-step3">Step 3</a>
      <a class="nav-pill" href="#sec-step4">Step 4: Visuals</a>
      <a class="nav-pill" href="#sec-blurbs">10-Min Blurbs</a>
      <a class="nav-pill" href="#sec-appendix">Appendix</a>
      <button type="button" class="ctrl-btn primary" id="btnExpandAll">Expand All</button>
      <button type="button" class="ctrl-btn" id="btnCollapseAll">Collapse All</button>
    </nav>
  </header>

  <main class="container">
    <section class="hero">
      <h1>Enterprise Vertex AI MLOps Maturity — Live Demo Runbook</h1>
      <p>End-to-end KFP v2 Pipelines, Execution Caching, Champion/Challenger Gating, Model Registry, 90/10 Canary Serving &amp; Model Monitoring v2</p>
      <div class="pill-row">
        <span class="meta-pill live">&#9679; LIVE &amp; VERIFIED IN {PROJECT_ID}</span>
        <span class="meta-pill">Model: housing-price-predictor (2697507192969363456)</span>
        <span class="meta-pill">Endpoint: 5472784492638765056 (90% v1 / 10% v2)</span>
        <span class="meta-pill">Monitor v2: 2141773884116959232</span>
        <span class="meta-pill">CT Service: housing-ct-trigger</span>
      </div>
    </section>

    <section id="sec-context">
      <details class="sec-fold">
        <summary>
          <span class="sum-left"><span class="step-badge neutral">CONTEXT</span><span class="sum-title">Architecture, 4-Step Flow &amp; Pipeline Input/Output Contract</span></span>
          <span class="sum-sub">Collapsed by default &middot; Click to expand</span>
        </summary>
        <div class="sec-body">
          <div class="say-box"><span class="say-tag">SAY</span>&ldquo;Submitting the PR kicks off our CI/CD pipeline. CI validates feature schemas, model code, IAM guardrails, and KFP v2 DAG compilation in an isolated runner before anything merges. Once it passes, CD publishes the versioned pipeline template to Artifact Registry and triggers a serverless Vertex AI Pipeline run — unlocking full-lifecycle MLOps across Experiments, Model Registry, Canary Endpoints, and continuous Model Monitoring v2.&rdquo;</div>
          <div class="flow-grid">
            <div class="flow-box"><strong>1. Edit Model Config / Skill on stage</strong><span>Tune GBM hyperparameters or add feature engineering skill on branch stage.</span></div>
            <div class="flow-box"><strong>2. Open PR stage &rarr; prod</strong><span>Triggers CI schema/unit/IAM checks + keyless GCP WIF authentication.</span></div>
            <div class="flow-box"><strong>3. Vertex AI Pipelines (7-Step KFP v2)</strong><span>Compiles &amp; uploads KFP template to Artifact Registry and runs serverless DAG.</span></div>
            <div class="flow-box"><strong>4. Registry, 90/10 Canary &amp; Monitor v2</strong><span>Registers @challenger, shifts 10% canary traffic, and schedules 12h drift audits.</span></div>
          </div>
          <div class="io-grid" id="pipeline-io-contract">
            <div class="io-col">
              <h4>1 &middot; Inputs Required</h4>
              <ul>
                <li><strong>Model Spec:</strong> <code>models/housing-price-predictor/model.yaml</code></li>
                <li><strong>Dataset Snapshot:</strong> <code>gs://sandbox-401718-mlops-demo/data/...</code> (or BigQuery / BigLake Iceberg)</li>
                <li><strong>Hyperparameters &amp; Gate:</strong> <code>max_iter</code>, <code>learning_rate</code>, <code>max_depth</code>, <code>max_rmse=45000.0</code></li>
                <li><strong>Immutable Containers &amp; Template:</strong> <code>mlops-components:latest</code>, <code>mlops-serving:latest</code>, AR KFP <code>vertex-mlops-training-pipeline</code></li>
              </ul>
            </div>
            <div class="io-col">
              <h4>2 &middot; 7-Step KFP v2 DAG</h4>
              <ul>
                <li><strong>Steps 1–2 (Cached):</strong> Ingest + Pandera Validation &amp; Leak-Free Split</li>
                <li><strong>Step 3:</strong> Bundled <code>ColumnTransformer</code> + <code>HistGradientBoostingRegressor</code></li>
                <li><strong>Step 4:</strong> Holdout RMSE/MAE/R2 + Champion Comparison + HTML Report</li>
                <li><strong>Steps 5–7 (<code>dsl.If</code>) or 5b (<code>dsl.Else</code>):</strong> Register, 90/10 Canary, Monitor v2</li>
              </ul>
            </div>
            <div class="io-col">
              <h4>3 &middot; Expected Outputs</h4>
              <ul>
                <li><strong>Cached Splits &amp; Baseline:</strong> Parquet splits + BQ <code>mlops_demo.housing_baseline</code> (200 rows)</li>
                <li><strong>Bundled Artifact &amp; Diagnostics:</strong> <code>model.joblib</code> + Interactive <code>residual_report.html</code></li>
                <li><strong>Experiment &amp; Registry Version:</strong> Run in <code>housing-price-predictor-exp</code> + Model <code>2697507192969363456</code> (<code>@champion</code> / <code>@challenger</code>)</li>
                <li><strong>Live Serving &amp; Drift Loop:</strong> Endpoint <code>5472784492638765056</code> (90/10) + Monitor v2 <code>2141773884116959232</code></li>
              </ul>
            </div>
          </div>
        </div>
      </details>
    </section>

    <section id="sec-prereq">
      <details class="sec-fold">
        <summary>
          <span class="sum-left"><span class="step-badge neutral">PREREQ</span><span class="sum-title">Pre-Demo Checklist &amp; 5 Pre-Opened Cloud Console Tabs</span></span>
          <span class="sum-sub">Collapsed by default &middot; Click to expand</span>
        </summary>
        <div class="sec-body">
          <div class="btn-row">
            <a class="console-link" href="{_esc(URLS['pipelines_list'])}" target="_blank" rel="noopener">1. Vertex AI Pipelines &#8599;</a>
            <a class="console-link" href="{_esc(URLS['experiments'])}" target="_blank" rel="noopener">2. Vertex AI Experiments &#8599;</a>
            <a class="console-link" href="{_esc(URLS['registry'])}" target="_blank" rel="noopener">3. Model Registry (2697507192969363456) &#8599;</a>
            <a class="console-link" href="{_esc(URLS['endpoint'])}" target="_blank" rel="noopener">4. Online Endpoint (90/10 Canary) &#8599;</a>
            <a class="console-link" href="{_esc(URLS['monitoring'])}" target="_blank" rel="noopener">5. Model Monitoring v2 &#8599;</a>
          </div>
        </div>
      </details>
    </section>
"""


def build_bottom_html(blurbs_html: str, v_pills: str, visuals_html: str) -> str:
    return f"""
    <section id="sec-step1">
      <details class="sec-fold" open>
        <summary>
          <span class="sum-left"><span class="step-badge">STEP 1</span><span class="sum-title">Tune Model Config or Add Feature Skill on Branch <code>stage</code> (3 Separate Commands)</span></span>
          <span class="sum-sub">Open by default</span>
        </summary>
        <div class="sec-body">
          <div class="cmd-card">
            <div class="cmd-head"><span>1A &middot; Switch to <code>stage</code> branch</span><button type="button" class="copy-btn" data-copy-id="cmdStep1a">Copy</button></div>
            <pre class="cmd-pre" id="cmdStep1a">cd ~/@ME/mlops-sim/vertex-mlops-maturity &amp;&amp; git checkout stage &amp;&amp; git pull --ff-only origin stage</pre>
          </div>
          <div class="cmd-card">
            <div class="cmd-head"><span>1B (Part 1) &middot; Launch interactive CLI</span><button type="button" class="copy-btn" data-copy-id="cmdStep1bOpen">Copy</button></div>
            <pre class="cmd-pre" id="cmdStep1bOpen">agy --model gemini-4-hydrogen-low</pre>
          </div>
          <div class="cmd-card">
            <div class="cmd-head"><span>1B (Part 2) &middot; Paste fast <code>/model-tuner</code> prompt (or <code>/skill-builder</code> fallback below)</span><button type="button" class="copy-btn" data-copy-id="cmdStep1bPrompt">Copy</button></div>
            <pre class="cmd-pre" id="cmdStep1bPrompt">/model-tuner create a new model tuning profile under models/housing-price-predictor/tuning/ that tunes HistGradientBoostingRegressor learning_rate and max_depth while preserving the max_rmse=45000 quality gate and 10% canary split.</pre>
          </div>
          <div class="cmd-card">
            <div class="cmd-head"><span>1B (Optional Alt) &middot; Paste <code>/skill-builder</code> feature engineering prompt</span><button type="button" class="copy-btn" data-copy-id="cmdStep1bAlt">Copy</button></div>
            <pre class="cmd-pre" id="cmdStep1bAlt">/skill-builder create a new retail promo demand feature engineering skill under skills/ that preserves leak-free train/test split and Pandera schema validation.</pre>
          </div>
          <div class="cmd-card">
            <div class="cmd-head"><span>1C &middot; Stage, commit &amp; push to <code>stage</code></span><button type="button" class="copy-btn" data-copy-id="cmdStep1c">Copy</button></div>
            <pre class="cmd-pre" id="cmdStep1c">git add . &amp;&amp; git commit -m "Add housing GBM tuning profile and feature engineering skill" &amp;&amp; git push origin stage</pre>
          </div>
        </div>
      </details>
    </section>

    <section id="sec-step2">
      <details class="sec-fold">
        <summary>
          <span class="sum-left"><span class="step-badge">STEP 2</span><span class="sum-title">Open <code>stage &rarr; prod</code> Pull Request in GitHub Console (No Merge Needed)</span></span>
          <span class="sum-sub">Collapsed by default &middot; Click to expand</span>
        </summary>
        <div class="sec-body">
          <div class="btn-row">
            <a class="console-link" href="{_esc(URLS['github_compare'])}" target="_blank" rel="noopener">Open stage &rarr; prod PR in GitHub Console &#8599;</a>
            <a class="console-link secondary" href="{_esc(URLS['github_stage'])}" target="_blank" rel="noopener">View stage Branch &#8599;</a>
            <a class="console-link secondary" href="{_esc(URLS['github_prod'])}" target="_blank" rel="noopener">View prod Branch &#8599;</a>
          </div>
          <p style="font-size:13px;color:var(--muted);margin:6px 0 10px">Verify <strong>base: prod &larr; compare: stage</strong>, then click <strong>Create pull request</strong> (do NOT merge during the demo).</p>
          <div class="cmd-card">
            <div class="cmd-head"><span>CLI Fallback &middot; Open PR via <code>gh pr create</code></span><button type="button" class="copy-btn" data-copy-id="cmdStep2Cli">Copy</button></div>
            <pre class="cmd-pre" id="cmdStep2Cli">gh pr create --repo {GITHUB_REPO} --base prod --head stage --title "Promote tuned housing GBM profile (stage -&gt; prod)" --body "Triggers CI validation and CD KFP v2 pipeline execution via keyless WIF."</pre>
          </div>
        </div>
      </details>
    </section>

    <section id="sec-step3">
      <details class="sec-fold">
        <summary>
          <span class="sum-left"><span class="step-badge">STEP 3</span><span class="sum-title">Watch Combined CI + CD GitHub Actions Pipeline (Keyless WIF &rarr; Vertex Pipelines)</span></span>
          <span class="sum-sub">Collapsed by default &middot; Click to expand</span>
        </summary>
        <div class="sec-body">
          <div class="btn-row">
            <a class="console-link" href="{_esc(URLS['github_actions'])}" target="_blank" rel="noopener">Open GitHub Actions Live Runs &#8599;</a>
            <a class="console-link secondary" href="{_esc(URLS['pipelines_list'])}" target="_blank" rel="noopener">Open Vertex AI Pipelines Console &#8599;</a>
          </div>
          <div class="say-box"><span class="say-tag">SAY</span>&ldquo;Opening the PR triggers our unified GitHub Actions workflow: Job 1 (<code>CI — Lint, Tests &amp; KFP v2 Compile</code>) runs Ruff, 23 pytest unit/IAM/serving checks, and compiles the 7-step KFP v2 YAML; Job 2 (<code>CD — Keyless WIF, AR KFP Publish &amp; Vertex AI Pipeline Trigger</code>) authenticates via keyless OIDC, pushes the versioned template to Artifact Registry, and submits the live Vertex AI PipelineJob.&rdquo;</div>
        </div>
      </details>
    </section>

    <section id="sec-step4">
      <details class="sec-fold" open>
        <summary>
          <span class="sum-left"><span class="step-badge vis">STEP 4</span><span class="sum-title">Walk Through Cloud Console — 10-Min Blurbs &amp; Visual Cards A&ndash;G</span></span>
          <span class="sum-sub">Open by default &middot; 7 Visuals (A&ndash;G)</span>
        </summary>
        <div class="sec-body">
          <div class="btn-row" style="margin-bottom:14px">
            <a class="console-link" href="{_esc(URLS['run_v2'])}" target="_blank" rel="noopener">Run #2: v2-challenger (Cache Hit) &#8599;</a>
            <a class="console-link" href="{_esc(URLS['run_v3'])}" target="_blank" rel="noopener">Run #3: v3-rejected (dsl.Else) &#8599;</a>
            <a class="console-link" href="{_esc(URLS['experiments'])}" target="_blank" rel="noopener">Experiments &#8599;</a>
            <a class="console-link" href="{_esc(URLS['registry'])}" target="_blank" rel="noopener">Model Registry &#8599;</a>
            <a class="console-link" href="{_esc(URLS['endpoint'])}" target="_blank" rel="noopener">Endpoint (90/10 Canary) &#8599;</a>
            <a class="console-link" href="{_esc(URLS['monitoring'])}" target="_blank" rel="noopener">Model Monitor v2 &#8599;</a>
          </div>
          <div class="btn-row" id="visual-order-index" style="margin-bottom:14px">{v_pills}</div>

          <section id="sec-blurbs">
            <details class="sec-fold">
              <summary>
                <span class="sum-left"><span class="step-badge neutral">10-MIN BLURBS</span><span class="sum-title">Function-First 1-Sentence Customer Blurbs (All 10 MLOps Surfaces)</span></span>
                <span class="sum-sub">Collapsed by default &middot; Click to expand</span>
              </summary>
              <div class="sec-body"><div class="blurb-grid">{blurbs_html}</div></div>
            </details>
          </section>

          {visuals_html}
        </div>
      </details>
    </section>

    <section id="sec-appendix">
      <details class="sec-fold">
        <summary>
          <span class="sum-left"><span class="step-badge neutral">APPENDIX</span><span class="sum-title">Databricks-to-Vertex AI Migration Matrix + Rollback &amp; Teardown Runbook</span></span>
          <span class="sum-sub">Collapsed by default &middot; Click to expand</span>
        </summary>
        <div class="sec-body">
          <h3 style="margin-top:0">1. Databricks / Multi-Cloud to Vertex AI Migration Mapping</h3>
          <table class="data-table">
            <thead>
              <tr><th>Capability</th><th>Legacy / Databricks Stack</th><th>Vertex AI Gold Standard (Target)</th><th>Day-1 Low-Friction Bridge (In Repo)</th></tr>
            </thead>
            <tbody>
              <tr><td><strong>CI/CD &amp; Auth</strong></td><td>Jenkins + Static Cloud Keys</td><td>GitHub Actions + Keyless GCP WIF</td><td><code>Jenkinsfile</code> + Keyless WIF / Workload Identity</td></tr>
              <tr><td><strong>Orchestration</strong></td><td>Databricks Workflows / Multi-Notebook Jobs</td><td>Vertex AI Pipelines (KFP v2 Serverless DAG)</td><td>Cloud Composer / Airflow (<code>orchestration/composer_dag.py</code>)</td></tr>
              <tr><td><strong>Data &amp; Tables</strong></td><td>Delta Lake / Unity Catalog / Snowflake / S3</td><td>BigQuery + BigLake Managed Iceberg</td><td><code>connectors/{'{'}snowflake_to_gcp,unity_catalog_delta_to_gcp,s3_gcs_transfer{'}'}</code></td></tr>
              <tr><td><strong>Experiment Tracking</strong></td><td>Self-Hosted / Databricks MLflow</td><td>Vertex AI Experiments (<code>housing-price-predictor-exp</code>)</td><td>Dual logger w/ optional <code>MLFLOW_TRACKING_URI</code> bridge</td></tr>
              <tr><td><strong>Model Governance</strong></td><td>MLflow Registry / Unity Catalog Models</td><td>Vertex AI Model Registry (<code>@champion</code> / <code>@challenger</code>)</td><td>Open Registry importing Spark/Databricks/Ray/sklearn artifacts</td></tr>
              <tr><td><strong>Online &amp; Batch Serving</strong></td><td>Separate Real-Time vs. Spark Batch Code</td><td>Vertex Online Endpoints (90/10 Canary) + Batch Prediction</td><td>Single decoupled FastAPI container + <code>deployment/batch_predict.py</code></td></tr>
              <tr><td><strong>Drift &amp; Retraining</strong></td><td>Manual SQL Checks / Cron Jobs</td><td>Vertex Model Monitoring v2 + Pub/Sub + Cloud Run CT</td><td><code>deployment/simulate_drift.py</code> + <code>deployment/ct_trigger_service/</code></td></tr>
            </tbody>
          </table>

          <h3 style="margin-top:18px">2. Operational Runbook — Promote, Rollback, Reset <code>stage</code> &amp; Teardown</h3>
          <div class="cmd-card">
            <div class="cmd-head"><span>Reset <code>stage</code> branch between demo rehearsals</span><button type="button" class="copy-btn" data-copy-id="cmdResetStage">Copy</button></div>
            <pre class="cmd-pre" id="cmdResetStage">cd ~/@ME/mlops-sim/vertex-mlops-maturity &amp;&amp; git checkout stage &amp;&amp; git reset --hard origin/prod &amp;&amp; git push --force-with-lease origin stage</pre>
          </div>
          <div class="cmd-card">
            <div class="cmd-head"><span>Promote <code>@challenger</code> to 100% <code>@champion</code> / Instant Rollback</span><button type="button" class="copy-btn" data-copy-id="cmdPromoteRollback">Copy</button></div>
            <pre class="cmd-pre" id="cmdPromoteRollback">uv run python deployment/promote_champion.py --model-dir models/housing-price-predictor
uv run python deployment/rollback_endpoint.py --model-dir models/housing-price-predictor</pre>
          </div>
          <div class="cmd-card">
            <div class="cmd-head"><span>Teardown Active Cost-Bearing Demo Resources (Preserves Repo &amp; WIF)</span><button type="button" class="copy-btn" data-copy-id="cmdTeardown">Copy</button></div>
            <pre class="cmd-pre" id="cmdTeardown">gcloud ai endpoints undeploy-model 5472784492638765056 --project={PROJECT_ID} --region={REGION} --deployed-model-id=4329140667147091968 --quiet
gcloud ai endpoints undeploy-model 5472784492638765056 --project={PROJECT_ID} --region={REGION} --deployed-model-id=3552269731425681408 --quiet
gcloud run services delete housing-ct-trigger --project={PROJECT_ID} --region={REGION} --quiet</pre>
          </div>
        </div>
      </details>
    </section>
  </main>

  <div id="toast" role="status" aria-live="polite">Copied to clipboard</div>
  <script>
  (function () {{
    var toast = document.getElementById("toast");
    function showToast(msg) {{
      if (!toast) return;
      toast.textContent = msg || "Copied to clipboard";
      toast.classList.add("show");
      setTimeout(function () {{ toast.classList.remove("show"); }}, 1600);
    }}
    document.addEventListener("click", function (ev) {{
      var btn = ev.target && ev.target.closest ? ev.target.closest("[data-copy-id]") : null;
      if (btn) {{
        var el = document.getElementById(btn.getAttribute("data-copy-id"));
        if (el && navigator.clipboard) {{
          navigator.clipboard.writeText(el.textContent.trim()).then(function () {{ showToast("Copied command!"); }});
        }}
        return;
      }}
      var link = ev.target && ev.target.closest ? ev.target.closest('a[href^="#"]') : null;
      if (link) {{
        var targetId = link.getAttribute("href").slice(1);
        var target = document.getElementById(targetId);
        if (target) {{
          var cur = target;
          while (cur) {{
            if (cur.tagName === "DETAILS") cur.open = true;
            cur = cur.parentElement;
          }}
          var inner = target.querySelector ? target.querySelector("details") : null;
          if (inner) inner.open = true;
        }}
      }}
    }});
    var expBtn = document.getElementById("btnExpandAll");
    var colBtn = document.getElementById("btnCollapseAll");
    if (expBtn) expBtn.addEventListener("click", function () {{
      document.querySelectorAll("details").forEach(function (d) {{ d.open = true; }});
    }});
    if (colBtn) colBtn.addEventListener("click", function () {{
      document.querySelectorAll("details").forEach(function (d) {{ d.open = false; }});
    }});
  }})();
  </script>
</body>
</html>
"""


def main() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    html_head = build_html()
    blurbs_html = "".join(
        f'<div class="blurb-card"><strong>{_esc(name)}</strong> &mdash; {_esc(desc)} '
        f'<div style="margin-top:6px"><a href="{_esc(anchor)}" style="font-size:12px;font-weight:700;color:#1d4ed8;margin-right:10px">Jump to Visual &darr;</a>'
        f'<a href="{_esc(url)}" target="_blank" rel="noopener" style="font-size:12px;font-weight:700;color:#ea580c">Open Console &#8599;</a></div></div>'
        for name, desc, anchor, url in BLURBS_10
    )
    v_pills = "".join(
        f'<a class="nav-pill" href="#{_esc(v["id"])}">Visual {_esc(v["letter"])}</a>'
        for v in VISUALS
    )
    full_html = html_head + build_bottom_html(blurbs_html, v_pills, _render_visual_cards())
    HTML_OUT.write_text(full_html, encoding="utf-8")
    if SYMLINK_OUT.is_symlink() or SYMLINK_OUT.exists():
        SYMLINK_OUT.unlink()
    SYMLINK_OUT.symlink_to(HTML_OUT)
    print(f"Wrote {HTML_OUT} ({HTML_OUT.stat().st_size:,} bytes) and symlink {SYMLINK_OUT}")


if __name__ == "__main__":
    main()

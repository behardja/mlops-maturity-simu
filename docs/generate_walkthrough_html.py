#!/usr/bin/env python3
"""Generate clean 1-page MLOps demo walkthrough HTML with embedded visual architecture diagram."""

from __future__ import annotations

from pathlib import Path

DOCS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = DOCS_DIR.parent
WORKSPACE_ROOT = PROJECT_ROOT.parent
HTML_OUT = DOCS_DIR / "demo_walkthrough_v2.html"
SYMLINK_OUT = WORKSPACE_ROOT / "demo_walkthrough_v2.html"

HTML_CONTENT = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>Vertex AI MLOps — Live Demo Walkthrough</title>
  <style>
    :root {
      --bg: #f8fafc; --card: #ffffff; --ink: #0f172a; --muted: #475569;
      --line: #e2e8f0; --brand: #1d4ed8; --code-bg: #0f172a; --code-ink: #f8fafc;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg); color: var(--ink); line-height: 1.55;
    }
    .wrap { max-width: 1120px; margin: 0 auto; padding: 28px 20px 60px; }
    h1 { margin: 0 0 6px; font-size: 24px; }
    .sub { margin: 0 0 20px; color: var(--muted); font-size: 14px; }
    .card {
      background: var(--card); border: 1px solid var(--line); border-radius: 12px;
      padding: 18px 20px; margin-bottom: 16px; box-shadow: 0 2px 8px rgba(15,23,42,0.03);
    }
    .card h2 { margin: 0 0 12px; font-size: 17px; color: var(--brand); }
    .arch-canvas {
      background-color: #ffffff;
      border: 1px solid #e2e8f0; border-radius: 14px; padding: 18px;
    }
    .arch-grid {
      display: grid; grid-template-columns: 220px 1fr; gap: 16px; align-items: stretch;
    }
    .arch-col-left { display: flex; flex-direction: column; gap: 10px; justify-content: space-between; }
    .arch-node {
      background: #fff; border: 1px solid #cbd5e1; border-radius: 10px; padding: 10px 12px;
      box-shadow: 0 2px 6px rgba(15,23,42,0.05); font-size: 12.5px;
    }
    .arch-node strong { display: block; font-size: 13px; color: #0f172a; margin-bottom: 2px; }
    .arch-node span { color: #64748b; font-size: 11.5px; }
    .arch-arrow-down { text-align: center; font-size: 12px; font-weight: 700; color: #475569; }
    .zone-l1 {
      background: rgba(254, 242, 242, 0.5); border: 2px dashed #f87171;
      border-radius: 14px; padding: 14px; margin-bottom: 14px;
    }
    .zone-l2 {
      background: rgba(240, 253, 244, 0.55); border: 2px dashed #4ade80;
      border-radius: 14px; padding: 14px;
    }
    .zone-head {
      display: inline-flex; align-items: center; gap: 6px; background: #fff;
      border: 1px solid #e2e8f0; border-radius: 999px; padding: 3px 12px;
      font-size: 12px; font-weight: 700; margin-bottom: 10px;
    }
    .nbadge {
      display: inline-flex; width: 20px; height: 20px; border-radius: 50%;
      background: #dcfce7; border: 1.5px solid #22c55e; color: #15803d;
      font-size: 11px; font-weight: 800; align-items: center; justify-content: center;
    }
    .kfp-row {
      display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; margin-bottom: 10px;
    }
    .kfp-step {
      background: #fff; border: 1px solid #cbd5e1; border-radius: 9px; padding: 8px;
      font-size: 11.5px; text-align: center; box-shadow: 0 1px 4px rgba(15,23,42,0.04);
    }
    .kfp-step strong { display: block; font-size: 12px; margin-bottom: 3px; }
    .pill-cache {
      display: inline-block; margin-top: 4px; background: #dcfce7; color: #15803d;
      font-size: 10px; font-weight: 700; padding: 1px 6px; border-radius: 999px;
    }
    .pill-gate {
      display: inline-block; margin-top: 4px; background: #fef3c7; color: #b45309;
      font-size: 10px; font-weight: 700; padding: 1px 6px; border-radius: 999px;
    }
    .l1-bottom { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    .l2-grid { display: grid; grid-template-columns: 1.3fr 1fr; gap: 12px; align-items: center; }
    .cicd-box {
      background: #eef2ff; border: 1px solid #c7d2fe; border-radius: 10px; padding: 10px 12px;
    }
    .cicd-steps { display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px; margin: 8px 0 0; }
    .cicd-pill {
      background: #dbeafe; color: #1e3a8a; border-radius: 6px; padding: 5px 6px;
      font-size: 11px; font-weight: 600; text-align: center;
    }
    .cmd-block { margin-bottom: 12px; }
    .cmd-block:last-child { margin-bottom: 0; }
    .cmd-head {
      display: flex; justify-content: space-between; align-items: center;
      font-size: 13px; font-weight: 700; margin-bottom: 4px;
    }
    .copy-btn {
      background: var(--brand); color: #fff; border: none; border-radius: 6px;
      padding: 4px 10px; font-size: 12px; font-weight: 600; cursor: pointer;
    }
    pre {
      margin: 0; padding: 11px 13px; background: var(--code-bg); color: var(--code-ink);
      border-radius: 7px; font-size: 12.5px; overflow-x: auto;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace; white-space: pre-wrap;
    }
    .btn-row { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 8px; }
    .link-btn {
      display: inline-block; text-decoration: none; font-size: 13px; font-weight: 600;
      padding: 8px 14px; border-radius: 7px; background: var(--brand); color: #fff;
    }
    .link-btn.secondary { background: #e2e8f0; color: var(--ink); }
    .surface { border-top: 1px solid var(--line); padding-top: 14px; margin-top: 14px; }
    .surface:first-of-type { border-top: none; padding-top: 0; margin-top: 0; }
    .surface-head { display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 8px; margin-bottom: 4px; }
    .surface-head h3 { margin: 0; font-size: 15px; }
    .surface-head a { font-size: 13px; font-weight: 700; color: var(--brand); text-decoration: none; }
    .surface p { margin: 4px 0; font-size: 13.5px; color: var(--muted); }
    .surface ul { margin: 6px 0 0; padding-left: 20px; font-size: 13.5px; }
    #toast {
      position: fixed; bottom: 18px; right: 18px; background: #0f172a; color: #fff;
      padding: 8px 14px; border-radius: 6px; font-size: 12.5px; font-weight: 600;
      opacity: 0; pointer-events: none; transition: opacity 0.2s;
    }
    #toast.show { opacity: 1; }
    @media (max-width: 900px) { .arch-grid, .kfp-row, .l1-bottom, .l2-grid { grid-template-columns: 1fr; } }
  </style>
</head>
<body>
  <main class="wrap">
    <h1>Vertex AI MLOps — Live Demo Guide</h1>
    <p class="sub">Project: <code>sandbox-401718</code> (<code>us-central1</code>) &middot; Repo: <code>behardja/mlops-maturity-simu</code></p>

    <section class="card">
      <h2>The Flow — Level 1 (Continuous Training) &amp; Level 2 (CI/CD)</h2>
      <div class="arch-canvas">
        <div class="arch-grid">
          <div class="arch-col-left">
            <div class="arch-node">
              <strong>Developers &amp; Data Scientists</strong>
              <span>Feature engineering &amp; model config</span>
            </div>
            <div class="arch-arrow-down">&darr; Experimentation</div>
            <div class="arch-node">
              <strong>Data Science Environment</strong>
              <span>Vertex Workbench &middot; Notebooks &middot; AGY CLI (<code>/add-component</code>)</span>
            </div>
            <div class="arch-arrow-down">&darr; Commit / PR (stage &rarr; prod)</div>
            <div class="arch-node">
              <strong>Source Repo: GitHub</strong>
              <span><code>behardja/mlops-maturity-simu</code></span>
            </div>
          </div>

          <div>
            <div class="zone-l1">
              <div class="zone-head"><span class="nbadge">2</span> Level 1 &middot; Vertex AI Pipelines (KFP v2) + Vertex Metadata, Experiments &amp; MLflow</div>
              <div class="kfp-row">
                <div class="kfp-step"><strong>Extract &amp; Spark Prep</strong><span class="pill-cache">Dataproc &middot; &#10003; Cached</span></div>
                <div class="kfp-step"><strong>Model Training</strong><span>Bundled <code>sklearn</code></span></div>
                <div class="kfp-step"><strong>Evaluate &amp; Gate</strong><span class="pill-gate">dsl.If / Else</span></div>
                <div class="kfp-step"><strong>Model Registry</strong><span><code>@champion</code></span></div>
                <div class="kfp-step"><strong>Model Serving</strong><span>90/10 Canary</span></div>
              </div>
              <div class="l1-bottom">
                <div class="arch-node">
                  <strong>Cloud Storage &amp; BQ</strong>
                  <span>Model Artifact &amp; Logs</span>
                </div>
                <div class="arch-node" style="border-color:#fca5a5">
                  <strong>Model Monitoring v2</strong>
                  <span>Drift &rarr; Pub/Sub Retrain</span>
                </div>
              </div>
            </div>

            <div class="zone-l2">
              <div class="zone-head"><span class="nbadge">3</span> Level 2 &middot; CI/CD (GitHub Actions)</div>
              <div class="l2-grid">
                <div class="cicd-box">
                  <strong style="font-size:12.5px;color:#1e3a8a">CI/CD &middot; GitHub Actions</strong>
                  <div class="cicd-steps">
                    <div class="cicd-pill">Run Pipeline</div>
                    <div class="cicd-pill">Keyless Auth (WIF)</div>
                    <div class="cicd-pill">Run Tests (CI)</div>
                    <div class="cicd-pill">Build &amp; Push</div>
                  </div>
                </div>
                <div class="arch-node">
                  <div style="margin-bottom:4px"><span class="nbadge">1</span> <strong style="display:inline">Artifact Registry</strong></div>
                  <span>Custom Serving Container &amp; KFP Template</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="card">
      <h2>Step 1: Add Serverless Spark Feature Component on <code>stage</code></h2>
      <div class="cmd-block">
        <div class="cmd-head"><span>1A &middot; Switch to <code>stage</code> branch</span><button type="button" class="copy-btn" data-copy-id="cmd1a">Copy</button></div>
        <pre id="cmd1a">cd ~/@ME/mlops-sim/vertex-mlops-maturity &amp;&amp; git checkout stage &amp;&amp; git pull --ff-only origin stage</pre>
      </div>
      <div class="cmd-block">
        <div class="cmd-head"><span>1B (Part 1) &middot; Launch AGY CLI</span><button type="button" class="copy-btn" data-copy-id="cmd1bOpen">Copy</button></div>
        <pre id="cmd1bOpen">agy --model gemini-4-hydrogen-low</pre>
      </div>
      <div class="cmd-block">
        <div class="cmd-head"><span>1B (Part 2) &middot; Paste prompt inside AGY CLI (~5s single-file write)</span><button type="button" class="copy-btn" data-copy-id="cmd1bPrompt">Copy</button></div>
        <pre id="cmd1bPrompt">/add-component create a new KFP v2 Serverless Spark feature preprocessing component under components/features/ that computes housing interaction ratios for the Vertex AI pipeline.</pre>
      </div>
      <div class="cmd-block">
        <div class="cmd-head"><span>1C &middot; Commit &amp; push to <code>stage</code></span><button type="button" class="copy-btn" data-copy-id="cmd1c">Copy</button></div>
        <pre id="cmd1c">git add . &amp;&amp; git commit -m "Add KFP v2 Serverless Spark feature preprocessing component" &amp;&amp; git push origin stage</pre>
      </div>
    </section>

    <section class="card">
      <h2>Step 2: Open <code>stage &rarr; prod</code> PR (Triggers Combined CI/CD)</h2>
      <p style="margin:0 0 8px;font-size:13.5px;color:var(--muted)">Click <strong>Create pull request</strong> (<code>base: prod &larr; compare: stage</code>) &mdash; no need to merge.</p>
      <div class="btn-row">
        <a class="link-btn" href="https://github.com/behardja/mlops-maturity-simu/compare/prod...stage?expand=1" target="_blank" rel="noopener">1. Open stage &rarr; prod PR in GitHub &#8599;</a>
        <a class="link-btn secondary" href="https://github.com/behardja/mlops-maturity-simu/actions" target="_blank" rel="noopener">2. Watch GitHub Actions CI/CD &#8599;</a>
      </div>
    </section>

    <section class="card">
      <h2>Step 3: Walk Through Vertex AI Console</h2>

      <div class="surface">
        <div class="surface-head">
          <h3>1. Vertex AI Pipelines &amp; Dataproc Serverless Spark</h3>
          <div>
            <a href="https://console.cloud.google.com/vertex-ai/pipelines/runs?project=sandbox-401718" target="_blank" rel="noopener" style="margin-right:14px">Open Pipelines &#8599;</a>
            <a href="https://console.cloud.google.com/dataproc/batches?project=sandbox-401718" target="_blank" rel="noopener">Open Spark Batches &#8599;</a>
          </div>
        </div>
        <ul>
          <li><strong>Serverless DAG orchestration:</strong> 7-step KFP v2 pipeline running isolated containers with zero cluster upkeep.</li>
          <li><strong>Walkthrough caching (set by parameter):</strong> <a href="https://console.cloud.google.com/vertex-ai/locations/us-central1/pipelines/runs/v2-challenger-tuned-spark?project=sandbox-401718" target="_blank" rel="noopener"><strong>v2-challenger-tuned &#8599;</strong></a> skips Steps 1&ndash;2 (<code>Cache Hit</code>) when only hyperparameters change; <a href="https://console.cloud.google.com/vertex-ai/locations/us-central1/pipelines/runs/v1-champion-baseline-spark?project=sandbox-401718" target="_blank" rel="noopener"><strong>v1-champion-baseline &#8599;</strong></a> runs all 7 steps.</li>
          <li><strong>Lineage &amp; quality gate (<code>dsl.If</code> / <code>dsl.Else</code>):</strong> Auto-tracks dataset-to-model lineage on <code>Train Model</code>; <a href="https://console.cloud.google.com/vertex-ai/locations/us-central1/pipelines/runs/v3-rejected-candidate-spark?project=sandbox-401718" target="_blank" rel="noopener"><strong>v3-rejected-candidate &#8599;</strong></a> blocks deployment when <code>RMSE &gt; threshold</code>.</li>
          <li><strong>Serverless Spark preprocessing:</strong> <a href="https://console.cloud.google.com/dataproc/batches/us-central1/housing-pyspark-prep-v1/monitoring?project=sandbox-401718" target="_blank" rel="noopener"><strong>housing-pyspark-prep-v1 &#8599;</strong></a> runs ephemeral PySpark feature engineering on GCS (<code>$0</code> idle cluster cost).</li>
        </ul>
      </div>

      <div class="surface">
        <div class="surface-head">
          <h3>2. Vertex AI Experiments &amp; MLflow Tracking (Dual-Logged)</h3>
          <div>
            <a href="https://console.cloud.google.com/vertex-ai/experiments/locations/us-central1/experiments/housing-price-predictor-exp/runs?project=sandbox-401718" target="_blank" rel="noopener" style="margin-right:14px">Open Vertex Experiments &#8599;</a>
            <a href="https://mlflow-tracking-ocfsaynada-uc.a.run.app/#/experiments/928012650318396521" target="_blank" rel="noopener" style="margin-right:14px">Open MLflow UI &#8599;</a>
            <a href="https://console.cloud.google.com/run/detail/us-central1/mlflow-tracking/metrics?project=sandbox-401718" target="_blank" rel="noopener">Cloud Run Service &#8599;</a>
          </div>
        </div>
        <ul>
          <li><strong>Dual-logged metrics:</strong> Every run logs hyperparameters and holdout metrics (<code>RMSE</code>, <code>MAE</code>, <code>R2</code>) to <strong>both</strong> Vertex Experiments and OSS MLflow (<a href="https://mlflow-tracking-ocfsaynada-uc.a.run.app/#/experiments/928012650318396521" target="_blank" rel="noopener"><strong>Open MLflow UI &#8599;</strong></a>).</li>
          <li><strong>Serverless MLflow on Cloud Run:</strong> Backed by GCS (<code>gs://sandbox-401718-mlops-demo/mlflow</code>) &mdash; zero VM or database maintenance.</li>
        </ul>
      </div>

      <div class="surface">
        <div class="surface-head">
          <h3>3. Vertex AI Model Registry</h3>
          <a href="https://console.cloud.google.com/vertex-ai/models/locations/us-central1/models/2697507192969363456/versions?project=sandbox-401718" target="_blank" rel="noopener">Open Model Registry &#8599;</a>
        </div>
        <ul>
          <li><strong>Central version governance:</strong> Required entry point for Vertex serving &amp; monitoring; tracks <code>v1</code> (<code>@champion</code>) and <code>v2</code> (<code>@challenger</code>) under one parent model.</li>
          <li><strong>Open model import:</strong> Register models trained in Vertex, Dataproc, Ray, or Databricks.</li>
        </ul>
      </div>

      <div class="surface">
        <div class="surface-head">
          <h3>4. Vertex AI Endpoints &mdash; Online &amp; Batch Serving</h3>
          <a href="https://console.cloud.google.com/vertex-ai/online-prediction/locations/us-central1/endpoints/5472784492638765056?project=sandbox-401718" target="_blank" rel="noopener">Open Online Endpoint &#8599;</a>
        </div>
        <ul>
          <li><strong>Decoupled serving container (<code>AIP_STORAGE_URI</code>):</strong> FastAPI image (<code>mlops-serving</code>) has no baked-in model; downloads <code>model.joblib</code> from GCS at startup.</li>
          <li><strong>90/10 canary split &amp; Batch:</strong> Routes <strong>90% <code>v1</code> (<code>@champion</code>) / 10% <code>v2</code> (<code>@challenger</code>)</strong> with BigQuery request-response logging (plus Serverless Batch Prediction from the same version).</li>
        </ul>
        <div class="cmd-block" style="margin-top:8px">
          <div class="cmd-head"><span>Sample JSON Request (for the Console &ldquo;Test your model&rdquo; box)</span><button type="button" class="copy-btn" data-copy-id="cmdSampleJson">Copy</button></div>
          <pre id="cmdSampleJson">{
  "instances": [
    {
      "LotFrontage": 70.0,
      "LotArea": 8450,
      "OverallQual": 7,
      "YearBuilt": 2003,
      "GrLivArea": 1710,
      "GarageCars": 2,
      "SaleType": "WD",
      "Neighborhood": "CollgCr"
    }
  ]
}</pre>
        </div>
        <p style="margin-top:6px"><strong>Expected Response:</strong> <code>{"predictions": [340106.69]}</code></p>
      </div>

      <div class="surface">
        <div class="surface-head">
          <h3>5. Vertex AI Model Monitoring v2</h3>
          <div>
            <a href="https://console.cloud.google.com/vertex-ai/model-monitoring/locations/us-central1/model-monitors/2141773884116959232?project=sandbox-401718" target="_blank" rel="noopener" style="margin-right:14px">Open Model Monitoring v2 &#8599;</a>
            <a href="https://console.cloud.google.com/vertex-ai/model-monitoring/locations/us-central1/model-monitors/2141773884116959232/model-monitoring-jobs/3892835211792089088?project=sandbox-401718" target="_blank" rel="noopener">Open Drift Charts &#8599;</a>
          </div>
        </div>
        <ul>
          <li><strong>Continuous drift &amp; skew detection:</strong> 12h scheduled job compares live BigQuery serving logs against the <code>housing_baseline</code> training split (<a href="https://console.cloud.google.com/vertex-ai/model-monitoring/locations/us-central1/model-monitors/2141773884116959232/model-monitoring-jobs/3892835211792089088?project=sandbox-401718" target="_blank" rel="noopener"><strong>Open Succeeded Drift Charts &#8599;</strong></a>).</li>
          <li><strong>Model-version attached (v2):</strong> View under <strong>Vertex AI &rarr; Model Monitoring</strong> or <strong>Model Registry &rarr; Version &rarr; Monitoring</strong>.</li>
        </ul>
      </div>
    </section>

    <section class="card">
      <h2>Step 4: Peripherals &amp; Supporting Infrastructure</h2>
      <ul style="margin:0;padding-left:20px;font-size:13.5px;line-height:1.7">
        <li><strong>Container Image Repo (<code>Artifact Registry &gt; Repositories &gt; mlops-containers</code>):</strong> Stores decoupled <code>mlops-serving</code> and <code>mlops-components</code> Docker images. (<a href="https://console.cloud.google.com/artifacts/docker/sandbox-401718/us-central1/mlops-containers?project=sandbox-401718" target="_blank" rel="noopener"><strong>Open &#8599;</strong></a>)</li>
        <li><strong>KFP Pipeline Repo (<code>Artifact Registry &gt; Repositories &gt; mlops-pipelines</code>):</strong> Stores SHA-versioned KFP v2 pipeline YAML templates (<code>v1</code>, <code>staging</code>, <code>prod</code>, <code>latest</code>). (<a href="https://console.cloud.google.com/artifacts/kfp/sandbox-401718/us-central1/mlops-pipelines?project=sandbox-401718" target="_blank" rel="noopener"><strong>Open &#8599;</strong></a>)</li>
        <li><strong>Artifacts &amp; Spark Bucket (<code>Cloud Storage &gt; Buckets &gt; sandbox-401718-mlops-demo</code>):</strong> Holds <code>model.joblib</code> artifacts, PySpark scripts (<code>spark/</code>), and the MLflow store (<code>mlflow/</code>). (<a href="https://console.cloud.google.com/storage/browser/sandbox-401718-mlops-demo?project=sandbox-401718" target="_blank" rel="noopener"><strong>Open &#8599;</strong></a>)</li>
        <li><strong>Baseline &amp; Serving Tables (<code>BigQuery &gt; Studio &gt; sandbox-401718 &gt; mlops_demo</code>):</strong> Holds <code>housing_raw</code>, <code>housing_baseline</code>, and live <code>housing_prediction_logs</code>. (<a href="https://console.cloud.google.com/bigquery?project=sandbox-401718&amp;ws=!1m4!1m3!3m2!1ssandbox-401718!2smlops_demo" target="_blank" rel="noopener"><strong>Open &#8599;</strong></a>)</li>
        <li><strong>Drift Alert Bus (<code>Pub/Sub &gt; Topics &gt; housing-price-predictor-retrain</code>):</strong> Routes Cloud Monitoring drift alerts to the Cloud Run CT trigger. (<a href="https://console.cloud.google.com/cloudpubsub/topic/detail/housing-price-predictor-retrain?project=sandbox-401718" target="_blank" rel="noopener"><strong>Open &#8599;</strong></a>)</li>
        <li><strong>Model CT Trigger (<code>Cloud Run &gt; Services &gt; housing-ct-trigger</code>):</strong> Event-driven subscriber that auto-submits a fresh Vertex AI <code>PipelineJob</code> on drift. (<a href="https://console.cloud.google.com/run/detail/us-central1/housing-ct-trigger/metrics?project=sandbox-401718" target="_blank" rel="noopener"><strong>Open &#8599;</strong></a>)</li>
      </ul>
    </section>
  </main>

  <div id="toast">Copied!</div>
  <script>
    document.addEventListener("click", function (e) {
      var btn = e.target.closest("[data-copy-id]");
      if (!btn) return;
      var el = document.getElementById(btn.getAttribute("data-copy-id"));
      if (!el || !navigator.clipboard) return;
      navigator.clipboard.writeText(el.textContent.trim()).then(function () {
        var t = document.getElementById("toast");
        t.classList.add("show");
        setTimeout(function () { t.classList.remove("show"); }, 1400);
      });
    });
  </script>
</body>
</html>
"""


def main() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    HTML_OUT.write_text(HTML_CONTENT, encoding="utf-8")
    if SYMLINK_OUT.is_symlink() or SYMLINK_OUT.exists():
        SYMLINK_OUT.unlink()
    SYMLINK_OUT.symlink_to(HTML_OUT)
    print(f"Wrote {HTML_OUT} ({HTML_OUT.stat().st_size:,} bytes) and symlink {SYMLINK_OUT}")


if __name__ == "__main__":
    main()

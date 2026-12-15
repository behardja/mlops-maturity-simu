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
      background-image: radial-gradient(#cbd5e1 1px, transparent 1px);
      background-size: 16px 16px;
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
      display: grid; grid-template-columns: repeat(6, 1fr); gap: 8px; margin-bottom: 10px;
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
    .l1-bottom { display: grid; grid-template-columns: 1fr 1.3fr; gap: 10px; }
    .l2-grid { display: grid; grid-template-columns: 1.4fr 1fr; gap: 12px; align-items: center; }
    .cicd-box {
      background: #eef2ff; border: 1px solid #c7d2fe; border-radius: 10px; padding: 10px 12px;
    }
    .cicd-steps { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; margin: 8px 0; }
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
    <p class="sub">Project: <code>sandbox-401718</code> (<code>us-central1</code>) &middot; Repo: <code>behardja/vertex-mlops-maturity</code></p>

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
              <span><code>behardja/vertex-mlops-maturity</code></span>
            </div>
          </div>

          <div>
            <div class="zone-l1">
              <div class="zone-head"><span class="nbadge">2</span> Continuous-Training Loop &middot; Level 1 &mdash; Vertex AI Pipelines (KFP v2) + Vertex ML Metadata</div>
              <div class="kfp-row">
                <div class="kfp-step"><strong>1. Ingest Data</strong><span>GCS CSV / BigQuery</span><br/><span class="pill-cache">&#10003; CACHED</span></div>
                <div class="kfp-step"><strong>2. Validate &amp; Split</strong><span>Pandera + leak-free</span><br/><span class="pill-cache">&#10003; CACHED</span></div>
                <div class="kfp-step"><strong>3. Train Model</strong><span>Bundled <code>sklearn</code> + Experiments</span></div>
                <div class="kfp-step"><strong>4. Evaluate Gate</strong><span>Holdout RMSE + HTML report</span><br/><span class="pill-gate">dsl.If / Else</span></div>
                <div class="kfp-step"><strong>5. Model Registry</strong><span><code>@champion</code> / <code>@challenger</code></span></div>
                <div class="kfp-step"><strong>6. Model Serving</strong><span>90/10 Canary + Batch</span></div>
              </div>
              <div class="l1-bottom">
                <div class="arch-node">
                  <strong>Cloud Storage &amp; BigQuery</strong>
                  <span>Bundled <code>model.joblib</code> artifact &middot; <code>housing_baseline</code> &amp; <code>housing_prediction_logs</code></span>
                </div>
                <div class="arch-node" style="border-color:#fca5a5">
                  <strong>7. Vertex AI Model Monitoring v2 &amp; CT Trigger</strong>
                  <span>12h drift/skew audit (PSI / Jensen-Shannon) &rarr; Pub/Sub <code>retrain</code> &rarr; Cloud Run <code>housing-ct-trigger</code></span>
                </div>
              </div>
            </div>

            <div class="zone-l2">
              <div class="zone-head"><span class="nbadge">3</span> Level 2 &middot; CI/CD Pipeline Automation (Keyless WIF)</div>
              <div class="l2-grid">
                <div class="cicd-box">
                  <strong style="font-size:12.5px;color:#1e3a8a">GitHub Actions (<code>pipeline.yml</code>: CI &rarr; CD)</strong>
                  <div class="cicd-steps">
                    <div class="cicd-pill">1. Ruff &amp; Pytest</div>
                    <div class="cicd-pill">2. Keyless WIF</div>
                    <div class="cicd-pill">3. Compile KFP</div>
                    <div class="cicd-pill">4. Push AR KFP</div>
                    <div class="cicd-pill">5. Run Pipeline</div>
                    <div class="cicd-pill">6. Prod Sign-off</div>
                  </div>
                </div>
                <div class="arch-node">
                  <div style="margin-bottom:4px"><span class="nbadge">1</span> <strong style="display:inline">Artifact Registry (Docker &amp; KFP)</strong></div>
                  <span>Decoupled FastAPI container (<code>mlops-serving</code>), KFP component image (<code>mlops-components</code>), &amp; SHA-versioned KFP templates</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="card">
      <h2>Step 1: Add Dummy Feature Engineering Component on <code>stage</code></h2>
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
        <pre id="cmd1bPrompt">/add-component create a new KFP v2 dummy feature engineering component under components/features/ that computes housing interaction ratios for the Vertex AI pipeline.</pre>
      </div>
      <div class="cmd-block">
        <div class="cmd-head"><span>1C &middot; Commit &amp; push to <code>stage</code></span><button type="button" class="copy-btn" data-copy-id="cmd1c">Copy</button></div>
        <pre id="cmd1c">git add . &amp;&amp; git commit -m "Add KFP v2 dummy feature engineering component" &amp;&amp; git push origin stage</pre>
      </div>
    </section>

    <section class="card">
      <h2>Step 2: Open <code>stage &rarr; prod</code> PR (Triggers Combined CI/CD)</h2>
      <p style="margin:0 0 8px;font-size:13.5px;color:var(--muted)">Click <strong>Create pull request</strong> (<code>base: prod &larr; compare: stage</code>) &mdash; no need to merge.</p>
      <div class="btn-row">
        <a class="link-btn" href="https://github.com/behardja/vertex-mlops-maturity/compare/prod...stage?expand=1" target="_blank" rel="noopener">1. Open stage &rarr; prod PR in GitHub &#8599;</a>
        <a class="link-btn secondary" href="https://github.com/behardja/vertex-mlops-maturity/actions" target="_blank" rel="noopener">2. Watch GitHub Actions CI/CD &#8599;</a>
      </div>
    </section>

    <section class="card">
      <h2>Step 3: Walk Through Vertex AI Console</h2>

      <div class="surface">
        <div class="surface-head">
          <h3>1. Vertex AI Pipelines</h3>
          <a href="https://console.cloud.google.com/vertex-ai/pipelines/runs?project=sandbox-401718" target="_blank" rel="noopener">Open Pipelines Console &#8599;</a>
        </div>
        <p><strong>What it is:</strong> Serverless 7-step KFP v2 DAG orchestration with step caching, lineage, and a <code>dsl.If</code> quality gate.</p>
        <ul>
          <li><a href="https://console.cloud.google.com/vertex-ai/locations/us-central1/pipelines/runs/v1-champion-baseline?project=sandbox-401718" target="_blank" rel="noopener"><strong>v1-champion-baseline &#8599;</strong></a>: All 7 steps green (<code>Ingest</code> &rarr; <code>Validate &amp; Split</code> &rarr; <code>Train</code> &rarr; <code>Evaluate &amp; Gate</code> &rarr; <code>Register</code> &rarr; <code>Deploy Canary</code> &rarr; <code>Configure Monitor v2</code>).</li>
          <li><a href="https://console.cloud.google.com/vertex-ai/locations/us-central1/pipelines/runs/v2-challenger-tuned?project=sandbox-401718" target="_blank" rel="noopener"><strong>v2-challenger-tuned &#8599;</strong></a>: Point out green <strong>Cache Hit</strong> on Steps 1 &amp; 2 (data didn't change, only model params changed) + <strong>Lineage</strong> graph on <code>Train Model</code>.</li>
          <li><a href="https://console.cloud.google.com/vertex-ai/locations/us-central1/pipelines/runs/v3-rejected-candidate?project=sandbox-401718" target="_blank" rel="noopener"><strong>v3-rejected-candidate &#8599;</strong></a>: Point out <code>dsl.Else</code> (<code>Log Quality Gate Rejection</code>) when RMSE exceeds the threshold.</li>
        </ul>
      </div>

      <div class="surface">
        <div class="surface-head">
          <h3>2. Vertex AI Experiments</h3>
          <a href="https://console.cloud.google.com/vertex-ai/experiments/locations/us-central1/experiments/housing-price-predictor-exp/runs?project=sandbox-401718" target="_blank" rel="noopener">Open Experiments &#8599;</a>
        </div>
        <p><strong>What it is:</strong> Managed side-by-side tracking of hyperparameters and holdout metrics (<code>RMSE</code>, <code>MAE</code>, <code>R2</code>) across runs with zero tracking server to maintain.</p>
      </div>

      <div class="surface">
        <div class="surface-head">
          <h3>3. Vertex AI Model Registry</h3>
          <a href="https://console.cloud.google.com/vertex-ai/models/locations/us-central1/models/2697507192969363456/versions?project=sandbox-401718" target="_blank" rel="noopener">Open Model Registry &#8599;</a>
        </div>
        <p><strong>What it is:</strong> Central model governance with version history and mutable aliases (<code>v1</code> = <code>@champion</code>, <code>v2</code> = <code>@challenger</code>).</p>
      </div>

      <div class="surface">
        <div class="surface-head">
          <h3>4. Vertex AI Endpoints &mdash; Online &amp; Batch Serving</h3>
          <a href="https://console.cloud.google.com/vertex-ai/online-prediction/locations/us-central1/endpoints/5472784492638765056?project=sandbox-401718" target="_blank" rel="noopener">Open Online Endpoint &#8599;</a>
        </div>
        <p><strong>What it is:</strong> Real-time HTTP serving (<code>/predict</code>) with a live <strong>90% <code>v1</code> (<code>@champion</code>) / 10% <code>v2</code> (<code>@challenger</code>)</strong> canary traffic split and BigQuery request-response logging (plus Serverless Batch Prediction from the same registered version).</p>
      </div>

      <div class="surface">
        <div class="surface-head">
          <h3>5. Vertex AI Model Monitoring v2 &amp; Continuous Training</h3>
          <a href="https://console.cloud.google.com/vertex-ai/model-monitoring/locations/us-central1/model-monitors/2141773884116959232?project=sandbox-401718" target="_blank" rel="noopener">Open Model Monitoring v2 &#8599;</a>
        </div>
        <p><strong>What it is:</strong> Continuous feature drift and training-serving skew detection on BigQuery logs that alerts Pub/Sub &rarr; Cloud Run (<code>housing-ct-trigger</code>) to auto-retrain the pipeline.</p>
      </div>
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

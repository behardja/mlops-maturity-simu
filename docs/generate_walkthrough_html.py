#!/usr/bin/env python3
"""Generate a clean, minimal 1-page MLOps demo walkthrough HTML."""

from __future__ import annotations

from pathlib import Path

DOCS_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = DOCS_DIR.parents[1]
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
    .wrap { max-width: 920px; margin: 0 auto; padding: 28px 20px 60px; }
    h1 { margin: 0 0 6px; font-size: 24px; }
    .sub { margin: 0 0 20px; color: var(--muted); font-size: 14px; }
    .card {
      background: var(--card); border: 1px solid var(--line); border-radius: 10px;
      padding: 18px 20px; margin-bottom: 16px;
    }
    .card h2 { margin: 0 0 10px; font-size: 17px; color: var(--brand); }
    .pitch-list { margin: 0; padding-left: 20px; font-size: 14.5px; }
    .pitch-list li { margin-bottom: 6px; }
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
    .copy-btn:hover { opacity: 0.9; }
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
    .surface {
      border-top: 1px solid var(--line); padding-top: 14px; margin-top: 14px;
    }
    .surface:first-of-type { border-top: none; padding-top: 0; margin-top: 0; }
    .surface-head {
      display: flex; justify-content: space-between; align-items: baseline;
      flex-wrap: wrap; gap: 8px; margin-bottom: 4px;
    }
    .surface-head h3 { margin: 0; font-size: 15px; }
    .surface-head a { font-size: 13px; font-weight: 700; color: var(--brand); text-decoration: none; }
    .surface-head a:hover { text-decoration: underline; }
    .surface p { margin: 4px 0; font-size: 13.5px; color: var(--muted); }
    .surface ul { margin: 6px 0 0; padding-left: 20px; font-size: 13.5px; }
    .surface li { margin-bottom: 4px; }
    #toast {
      position: fixed; bottom: 18px; right: 18px; background: #0f172a; color: #fff;
      padding: 8px 14px; border-radius: 6px; font-size: 12.5px; font-weight: 600;
      opacity: 0; pointer-events: none; transition: opacity 0.2s;
    }
    #toast.show { opacity: 1; }
  </style>
</head>
<body>
  <main class="wrap">
    <h1>Vertex AI MLOps — Live Demo Guide</h1>
    <p class="sub">Project: <code>sandbox-401718</code> (<code>us-central1</code>) &middot; Repo: <code>behardja/vertex-mlops-maturity</code></p>

    <section class="card">
      <h2>Executive Pitch (30 Seconds)</h2>
      <ul class="pitch-list">
        <li>Submitting the PR kicks off CI/CD.</li>
        <li>CI runs unit tests, schema checks, and compiles the KFP v2 pipeline YAML.</li>
        <li>CD uploads the versioned pipeline to Artifact Registry and runs it on <strong>Vertex AI Pipelines</strong> &mdash; feeding Experiments, Model Registry, Canary Endpoints, and Model Monitoring v2.</li>
      </ul>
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

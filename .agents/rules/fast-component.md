---
activation: always
description: Ultra-fast 1-tool-call rule when asked to add or create a KFP v2 Serverless Spark feature preprocessing component under components/features/.
---

# Fast KFP v2 Serverless Spark Feature Component Rule

Whenever the user asks to create or add a KFP v2 dummy or Serverless Spark feature engineering component under `components/features/` (whether via `/add-component` or a plain prompt):

1. **ZERO exploration:** Do **NOT** call `read_file`, `list_dir`, `find_by_name`, `grep_search`, or `run_command`.
2. **Single `write_file` call ONLY:** Immediately call `write_file` **once** (`Overwrite: true`) to create `components/features/feature_eng_<suffix>.py` using a unique 4-character lowercase alphanumeric suffix (e.g. `a7f2`, `k9m4`, `x3p8`, with `# Revision: <suffix>` at the top) defining `SPARK_SCRIPT_URI = "gs://YOUR_PROJECT_ID-mlops-demo/spark/housing_pyspark_prep.py"`, `run_dummy_feature_engineering(df: pd.DataFrame) -> pd.DataFrame`, and `@dsl.component(base_image=COMPONENT_IMAGE, install_kfp_package=False) def dummy_feature_engineering_op(...) -> int:` (do NOT include `from __future__ import annotations` so KFP v2 artifact type annotations remain runtime types).
3. Reply with a single sentence citing the created file path.

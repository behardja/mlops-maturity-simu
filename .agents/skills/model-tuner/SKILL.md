---
name: model-tuner
description: Rapidly update hyperparameters or evaluation gate thresholds in a model's model.yaml in a single edit_file call with zero exploration.
---

# Fast Model Tuner

When asked to tune a model parameter or evaluation gate (e.g. `max_iter`, `learning_rate`, `max_depth`, `max_rmse`, `canary_traffic_pct`):
1. Do **NOT** list directories or run shell commands.
2. Read only the target `models/<model>/model.yaml` if needed (default: `models/housing-price-predictor/model.yaml`).
3. Immediately apply the requested YAML value change using a single `edit_file` call.
4. Reply with a 1-line summary citing the file path and exact old -> new value.

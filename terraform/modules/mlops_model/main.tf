locals {
  baseline_table        = try(var.config.bigquery.baseline_table, "${replace(var.model_name, "-", "_")}_baseline")
  prediction_logs_table = try(var.config.bigquery.prediction_logs_table, "${replace(var.model_name, "-", "_")}_prediction_logs")
  retrain_topic         = try(var.config.monitoring.retrain_topic, "${var.model_name}-retrain")
  drift_threshold       = try(var.config.monitoring.drift_threshold, 0.1)
  schedule_cron         = try(var.config.monitoring.schedule_cron, "0 3 * * 1")
}

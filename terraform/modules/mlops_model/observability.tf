resource "google_monitoring_alert_policy" "drift" {
  project               = var.project_id
  display_name          = "${var.model_name} — Feature Drift & Skew Alert"
  combiner              = "OR"
  notification_channels = var.notification_channels

  conditions {
    display_name = "Feature skew distance > ${local.drift_threshold}"
    condition_threshold {
      filter          = "metric.type=\"aiplatform.googleapis.com/model/feature_skew_distance\" AND resource.labels.model_display_name=\"${var.model_name}\""
      comparison      = "COMPARISON_GT"
      threshold_value = local.drift_threshold
      duration        = "300s"
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_MAX"
      }
    }
  }

  documentation {
    content   = "Feature drift/skew breached ${local.drift_threshold} for ${var.model_name}. Pub/Sub topic ${local.retrain_topic} triggers automated retraining."
    mime_type = "text/markdown"
  }
}

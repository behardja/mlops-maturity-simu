resource "google_pubsub_topic" "retrain" {
  project = var.project_id
  name    = local.retrain_topic
  labels = {
    model = var.model_name
    stage = "continuous-training"
  }
}

resource "google_cloud_scheduler_job" "weekly_ct" {
  count       = var.enable_scheduled_ct ? 1 : 0
  project     = var.project_id
  region      = var.region
  name        = "${var.model_name}-weekly-ct"
  description = "Weekly scheduled Continuous Training trigger for ${var.model_name}"
  schedule    = local.schedule_cron
  time_zone   = "UTC"

  pubsub_target {
    topic_name = google_pubsub_topic.retrain.id
    data = base64encode(jsonencode({
      model_name = var.model_name
      reason     = "scheduled_weekly_retrain"
    }))
  }
}

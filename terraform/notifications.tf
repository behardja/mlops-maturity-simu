resource "google_monitoring_notification_channel" "email" {
  count        = var.notification_email != "" ? 1 : 0
  project      = local.project_id
  display_name = "MLOps Platform Drift Alerts"
  type         = "email"

  labels = {
    email_address = var.notification_email
  }

  depends_on = [google_project_service.required]
}

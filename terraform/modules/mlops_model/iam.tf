// Dedicated per-model least-privilege service account for pipeline execution
// and monitoring triggers. Keyless only — no static JSON service-account keys.

resource "google_service_account" "model" {
  project      = var.project_id
  account_id   = "${var.model_name}-sa"
  display_name = "Vertex MLOps — ${var.model_name}"
}

resource "google_project_iam_member" "model_roles" {
  for_each = toset([
    "roles/aiplatform.user",
    "roles/artifactregistry.reader",
    "roles/bigquery.dataEditor",
    "roles/bigquery.jobUser",
    "roles/monitoring.metricWriter",
    "roles/pubsub.publisher",
    "roles/storage.objectAdmin",
  ])
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.model.email}"
}

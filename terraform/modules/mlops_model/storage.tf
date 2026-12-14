resource "google_bigquery_table" "baseline" {
  project             = var.project_id
  dataset_id          = var.bq_dataset_id
  table_id            = local.baseline_table
  description         = "Training baseline split for Model Monitoring v2 (${var.model_name})"
  deletion_protection = false
}

resource "google_bigquery_table" "prediction_logs" {
  project             = var.project_id
  dataset_id          = var.bq_dataset_id
  table_id            = local.prediction_logs_table
  description         = "Online prediction request-response logs (${var.model_name})"
  deletion_protection = false
}

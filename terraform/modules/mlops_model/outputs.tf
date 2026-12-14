output "service_account_email" {
  value = google_service_account.model.email
}

output "retrain_topic_id" {
  value = google_pubsub_topic.retrain.id
}

output "baseline_table_id" {
  value = "${var.project_id}.${var.bq_dataset_id}.${google_bigquery_table.baseline.table_id}"
}

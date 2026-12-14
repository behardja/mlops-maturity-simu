output "project_id" {
  value = local.project_id
}

output "region" {
  value = local.region
}

output "staging_bucket" {
  value = "gs://${google_storage_bucket.staging.name}"
}

output "docker_repository" {
  value = "${local.region}-docker.pkg.dev/${local.project_id}/${google_artifact_registry_repository.containers.repository_id}"
}

output "kfp_repository" {
  value = "https://${local.region}-kfp.pkg.dev/${local.project_id}/${google_artifact_registry_repository.pipelines.repository_id}"
}

output "bigquery_dataset" {
  value = "${local.project_id}:${google_bigquery_dataset.mlops_demo.dataset_id}"
}

output "models" {
  value = {
    for k, m in module.mlops_model : k => {
      service_account = m.service_account_email
      retrain_topic   = m.retrain_topic_id
      baseline_table  = m.baseline_table_id
    }
  }
}

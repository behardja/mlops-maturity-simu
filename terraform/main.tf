// Root module — provisions shared MLOps platform resources and fans out one
// mlops_model module per discovered models/<name>/model.yaml folder.

locals {
  global = yamldecode(file("${path.root}/../configs/defaults.yaml"))

  project_id     = var.project_id != "" ? var.project_id : local.global.project_id
  region         = var.region != "" ? var.region : local.global.region
  staging_bucket = replace(local.global.staging_bucket, "gs://", "")
  ar_docker_repo = local.global.ar_docker_repo
  ar_kfp_repo    = local.global.ar_kfp_repo
  bq_dataset     = local.global.bq_dataset

  model_files = fileset("${path.root}/../models", "*/model.yaml")
  models = {
    for f in local.model_files :
    dirname(f) => yamldecode(file("${path.root}/../models/${f}"))
  }
}

resource "google_storage_bucket" "staging" {
  name                        = local.staging_bucket
  project                     = local.project_id
  location                    = local.region
  uniform_bucket_level_access = true
  force_destroy               = false

  versioning {
    enabled = true
  }

  depends_on = [google_project_service.required]
}

resource "google_artifact_registry_repository" "containers" {
  project       = local.project_id
  location      = local.region
  repository_id = local.ar_docker_repo
  format        = "DOCKER"
  description   = "Component and decoupled FastAPI serving Docker images"
  depends_on    = [google_project_service.required]
}

resource "google_artifact_registry_repository" "pipelines" {
  project       = local.project_id
  location      = local.region
  repository_id = local.ar_kfp_repo
  format        = "KFP"
  description   = "Versioned Kubeflow Pipelines v2 YAML templates"
  depends_on    = [google_project_service.required]
}

resource "google_bigquery_dataset" "mlops_demo" {
  project                    = local.project_id
  dataset_id                 = local.bq_dataset
  location                   = local.region
  description                = "Training baselines, prediction request-response logs, and batch outputs"
  delete_contents_on_destroy = false
  depends_on                 = [google_project_service.required]
}

module "mlops_model" {
  source   = "./modules/mlops_model"
  for_each = local.models

  project_id            = local.project_id
  region                = local.region
  model_name            = each.key
  config                = each.value
  bq_dataset_id         = google_bigquery_dataset.mlops_demo.dataset_id
  enable_scheduled_ct   = var.enable_scheduled_ct
  notification_channels = var.notification_email != "" ? [google_monitoring_notification_channel.email[0].id] : []

  depends_on = [
    google_project_service.required,
    google_storage_bucket.staging,
    google_bigquery_dataset.mlops_demo,
  ]
}

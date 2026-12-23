// Vertex AI Workbench (with automated idle shutdown), Dataproc Serverless Spark
// session template (30m idle_ttl), and optional scale-to-zero Cloud Run MLflow server.

locals {
  workbench_zone = var.zone != "" ? var.zone : "${local.region}-a"
}

resource "google_service_account" "workbench" {
  count        = var.enable_workbench ? 1 : 0
  project      = local.project_id
  account_id   = "mlops-workbench-sa"
  display_name = "Vertex AI Workbench & Serverless Spark Developer SA"
  depends_on   = [google_project_service.required]
}

resource "google_project_iam_member" "workbench_roles" {
  for_each = var.enable_workbench ? toset([
    "roles/aiplatform.user",
    "roles/artifactregistry.reader",
    "roles/bigquery.dataEditor",
    "roles/bigquery.jobUser",
    "roles/dataproc.worker",
    "roles/dataproc.editor",
    "roles/storage.objectAdmin",
  ]) : toset([])
  project = local.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.workbench[0].email}"
}

resource "google_workbench_instance" "data_science" {
  count    = var.enable_workbench ? 1 : 0
  project  = local.project_id
  location = local.workbench_zone
  name     = "mlops-data-science-workbench"

  gce_setup {
    machine_type = var.workbench_machine_type

    service_accounts {
      email = google_service_account.workbench[0].email
    }

    dynamic "container_image" {
      for_each = var.workbench_custom_container_uri != "" ? [var.workbench_custom_container_uri] : []
      content {
        repository = split(":", container_image.value)[0]
        tag        = try(split(":", container_image.value)[1], "latest")
      }
    }

    boot_disk {
      disk_size_gb = 150
      disk_type    = "PD_BALANCED"
    }

    // Automated idle shutdown stops the underlying GCE VM after inactivity so
    // notebook compute and kernel-attached Spark sessions never bill overnight.
    metadata = {
      "idle-shutdown"         = "true"
      "idle-shutdown-timeout" = tostring(var.workbench_idle_timeout_minutes)
      "enable-oslogin"        = "TRUE"
    }
  }

  depends_on = [google_project_service.required]
}

// Interactive Dataproc Serverless Spark session template for VS Code / Workbench
// (`google-cloud-spark-connect`). Enforces a 30-minute idle_ttl (1800s) and dynamic
// executor allocation so idle interactive Spark sessions auto-terminate.
resource "google_dataproc_session_template" "serverless_spark_workbench" {
  count    = var.enable_workbench ? 1 : 0
  project  = local.project_id
  location = local.region
  name     = "projects/${local.project_id}/locations/${local.region}/sessionTemplates/serverless-spark-workbench-template"

  environment_config {
    execution_config {
      idle_ttl        = "1800s"
      service_account = google_service_account.workbench[0].email
    }
  }

  runtime_config {
    version = "2.2"
    properties = {
      "spark.dynamicAllocation.enabled"          = "true"
      "spark.dynamicAllocation.InitialExecutors" = "2"
      "spark.dynamicAllocation.minExecutors"     = "2"
      "spark.dynamicAllocation.maxExecutors"     = "8"
    }
  }

  jupyter_session {
    kernel       = "PYTHON"
    display_name = "Serverless Spark (Python 3.11 + Auto-Shutdown)"
  }

  depends_on = [google_project_service.required]
}

// Scale-to-zero Cloud Run MLflow Tracking Server backed by GCS FUSE volume mount.
resource "google_cloud_run_v2_service" "mlflow_tracking" {
  count    = var.enable_mlflow_server ? 1 : 0
  project  = local.project_id
  location = local.region
  name     = "mlflow-tracking"
  ingress  = "INGRESS_TRAFFIC_ALL"

  template {
    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }

    volumes {
      name = "mlflow-gcs"
      gcs {
        bucket    = google_storage_bucket.staging.name
        read_only = false
      }
    }

    containers {
      image = "${local.region}-docker.pkg.dev/${local.project_id}/${local.ar_docker_repo}/mlflow-server:latest"

      ports {
        container_port = 8080
      }

      env {
        name  = "MLFLOW_BACKEND_STORE_URI"
        value = "sqlite:////mnt/gcs/mlflow/mlflow.db"
      }

      env {
        name  = "MLFLOW_ARTIFACT_ROOT"
        value = "gs://${google_storage_bucket.staging.name}/mlflow/artifacts"
      }

      volume_mounts {
        name       = "mlflow-gcs"
        mount_path = "/mnt/gcs"
      }
    }
  }

  depends_on = [
    google_project_service.required,
    google_storage_bucket.staging,
  ]
}

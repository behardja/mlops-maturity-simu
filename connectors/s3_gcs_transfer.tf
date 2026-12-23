# Reference Storage Transfer Service job syncing AWS S3 feature drops into GCS.
# Uses keyless AWS IAM Role Federation (no long-lived AWS or GCP static access keys).

variable "gcp_project_id" {
  type    = string
  default = "YOUR_PROJECT_ID"
}

variable "aws_s3_bucket" {
  type        = string
  description = "Source AWS S3 bucket containing upstream feature snapshots."
}

variable "aws_role_arn" {
  type        = string
  description = "AWS IAM Role ARN trusting the Google Storage Transfer Service identity."
}

variable "gcs_destination_bucket" {
  type    = string
  default = "YOUR_PROJECT_ID-mlops-demo"
}

resource "google_storage_transfer_job" "s3_to_gcs_features" {
  description = "Daily keyless S3 -> GCS feature landing sync for Vertex AI MLOps pipelines"
  project     = var.gcp_project_id

  transfer_spec {
    aws_s3_data_source {
      bucket_name = var.aws_s3_bucket
      role_arn    = var.aws_role_arn
      path        = "mlops-features/"
    }

    gcs_data_sink {
      bucket_name = var.gcs_destination_bucket
      path        = "landing/s3/"
    }

    transfer_options {
      overwrite_objects_already_existing_in_sink = true
      delete_objects_unique_in_sink              = false
    }
  }

  schedule {
    schedule_start_date {
      year  = 2026
      month = 1
      day   = 1
    }
    start_time_of_day {
      hours   = 2
      minutes = 0
      seconds = 0
      nanos   = 0
    }
  }
}

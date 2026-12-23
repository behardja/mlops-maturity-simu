variable "project_id" {
  type        = string
  description = "GCP project ID (defaults to project_id in configs/defaults.yaml)."
  default     = ""
}

variable "region" {
  type        = string
  description = "GCP region (defaults to region in configs/defaults.yaml)."
  default     = ""
}

variable "zone" {
  type        = string
  description = "GCP zone for Vertex AI Workbench instances (defaults to <region>-a)."
  default     = ""
}

variable "notification_email" {
  type        = string
  description = "Optional email for drift alert notification channel."
  default     = ""
}

variable "enable_scheduled_ct" {
  type        = bool
  description = "Create weekly Cloud Scheduler -> Pub/Sub CT trigger jobs per model."
  default     = true
}

variable "enable_workbench" {
  type        = bool
  description = "Provision managed Vertex AI Workbench instance with automated idle shutdown."
  default     = false
}

variable "workbench_machine_type" {
  type        = string
  description = "Machine type for the Vertex AI Workbench instance."
  default     = "e2-standard-4"
}

variable "workbench_idle_timeout_minutes" {
  type        = number
  description = "Idle timeout in minutes before Vertex AI Workbench automatically shuts down the VM."
  default     = 60
}

variable "workbench_custom_container_uri" {
  type        = string
  description = "Optional custom Docker container image URI for Vertex AI Workbench."
  default     = ""
}

variable "enable_mlflow_server" {
  type        = bool
  description = "Provision scale-to-zero Cloud Run MLflow Tracking Server backed by GCS."
  default     = false
}

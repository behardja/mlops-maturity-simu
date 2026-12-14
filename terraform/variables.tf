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

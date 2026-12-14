variable "project_id" {
  type = string
}

variable "region" {
  type = string
}

variable "model_name" {
  type = string
}

variable "config" {
  type = any
}

variable "bq_dataset_id" {
  type = string
}

variable "enable_scheduled_ct" {
  type    = bool
  default = true
}

variable "notification_channels" {
  type    = list(string)
  default = []
}

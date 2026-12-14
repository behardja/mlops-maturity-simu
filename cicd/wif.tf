// Workload Identity Federation — keyless GitHub Actions -> GCP auth for MLOps CD.
// Zero long-lived service account keys; all granted roles stay within the reviewed
// deny-by-default allowlist enforced in tests/test_identity.py.

variable "project_id" {
  type    = string
  default = ""
}

variable "region" {
  type    = string
  default = ""
}

variable "github_repo" {
  type        = string
  default     = ""
  description = "owner/repo allowed to exchange GitHub OIDC tokens"
}

locals {
  global      = yamldecode(file("${path.root}/../configs/defaults.yaml"))
  project_id  = var.project_id != "" ? var.project_id : local.global.project_id
  region      = var.region != "" ? var.region : local.global.region
  github_repo = var.github_repo != "" ? var.github_repo : try(local.global.cicd.github_repo, "")

  required_services = [
    "iam.googleapis.com",
    "sts.googleapis.com",
    "iamcredentials.googleapis.com",
    "artifactregistry.googleapis.com",
    "cloudbuild.googleapis.com",
    "aiplatform.googleapis.com",
  ]

  deployer_roles = [
    "roles/aiplatform.user",
    "roles/artifactregistry.writer",
    "roles/bigquery.dataEditor",
    "roles/bigquery.jobUser",
    "roles/iam.serviceAccountUser",
    "roles/monitoring.editor",
    "roles/pubsub.editor",
    "roles/storage.objectAdmin",
  ]
}

resource "google_project_service" "required" {
  for_each           = toset(local.required_services)
  project            = local.project_id
  service            = each.value
  disable_on_destroy = false
}

resource "google_iam_workload_identity_pool" "github" {
  project                   = local.project_id
  workload_identity_pool_id = "github-actions-pool"
  display_name              = "GitHub Actions Pool"
  depends_on                = [google_project_service.required]
}

resource "google_iam_workload_identity_pool_provider" "github" {
  project                            = local.project_id
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = "github-oidc-provider"
  display_name                       = "GitHub OIDC Provider"

  attribute_mapping = {
    "google.subject"       = "assertion.sub"
    "attribute.repository" = "assertion.repository"
  }

  attribute_condition = "assertion.repository == \"${local.github_repo}\""

  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

resource "google_service_account" "deployer" {
  project      = local.project_id
  account_id   = "mlops-cd-deployer"
  display_name = "Vertex MLOps CD Deployer"
  depends_on   = [google_project_service.required]
}

resource "google_service_account_iam_member" "wif_bind" {
  service_account_id = google_service_account.deployer.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github.name}/attribute.repository/${local.github_repo}"
}

resource "google_project_iam_member" "deployer_roles" {
  for_each = toset(local.deployer_roles)
  project  = local.project_id
  role     = each.value
  member   = "serviceAccount:${google_service_account.deployer.email}"
}

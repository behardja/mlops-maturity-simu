output "project_id" {
  value = local.project_id
}

output "region" {
  value = local.region
}

output "workload_identity_provider" {
  value = google_iam_workload_identity_pool_provider.github.name
}

output "deployer_service_account" {
  value = google_service_account.deployer.email
}

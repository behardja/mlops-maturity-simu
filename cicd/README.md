# Keyless CI/CD Foundation (`cicd/`)

Provisions Workload Identity Federation (WIF) so GitHub Actions authenticates to Google Cloud without static JSON service account keys.

## Apply & Wire GitHub Variables

```bash
terraform -chdir=cicd init
terraform -chdir=cicd apply

gh variable set GCP_PROJECT_ID --body "$(terraform -chdir=cicd output -raw project_id)"
gh variable set GCP_REGION     --body "$(terraform -chdir=cicd output -raw region)"
gh variable set WIF_PROVIDER   --body "$(terraform -chdir=cicd output -raw workload_identity_provider)"
gh variable set DEPLOYER_SA    --body "$(terraform -chdir=cicd output -raw deployer_service_account)"
gh variable set PIPELINE_SA    --body "$(terraform -chdir=cicd output -raw deployer_service_account)"
```

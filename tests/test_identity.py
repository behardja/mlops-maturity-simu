"""Identity, least-privilege IAM, and cost-guardrail lint for Terraform & CI/CD WIF.

Deny-by-default: adding any IAM role in terraform/modules/mlops_model/iam.tf,
terraform/workbench.tf, or cicd/wif.tf requires explicitly adding it to the
reviewed allowlist below. Long-lived JSON service-account keys
(google_service_account_key) and primitive roles (roles/owner, roles/editor)
are unconditionally rejected.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MODEL_IAM = REPO / "terraform" / "modules" / "mlops_model" / "iam.tf"
WORKBENCH_TF = REPO / "terraform" / "workbench.tf"
CICD_WIF = REPO / "cicd" / "wif.tf"

MODEL_SA_ROLES = {
    "roles/aiplatform.user",
    "roles/artifactregistry.reader",
    "roles/bigquery.dataEditor",
    "roles/bigquery.jobUser",
    "roles/monitoring.metricWriter",
    "roles/pubsub.publisher",
    "roles/storage.objectAdmin",
}

WORKBENCH_SA_ROLES = {
    "roles/aiplatform.user",
    "roles/artifactregistry.reader",
    "roles/bigquery.dataEditor",
    "roles/bigquery.jobUser",
    "roles/dataproc.editor",
    "roles/dataproc.worker",
    "roles/storage.objectAdmin",
}

DEPLOYER_SA_ROLES = {
    "roles/aiplatform.user",
    "roles/artifactregistry.writer",
    "roles/bigquery.dataEditor",
    "roles/bigquery.jobUser",
    "roles/iam.serviceAccountUser",
    "roles/iam.workloadIdentityUser",
    "roles/monitoring.editor",
    "roles/pubsub.editor",
    "roles/storage.objectAdmin",
}

FORBIDDEN_ROLES = {"roles/owner", "roles/editor"}


def _extract_roles(path: Path) -> set[str]:
    return set(re.findall(r"roles/[A-Za-z0-9._]+", path.read_text(encoding="utf-8")))


def test_dedicated_per_model_service_account() -> None:
    text = MODEL_IAM.read_text(encoding="utf-8")
    assert '"${var.model_name}-sa"' in text


def test_model_sa_roles_within_allowlist() -> None:
    extra = _extract_roles(MODEL_IAM) - MODEL_SA_ROLES
    assert not extra, f"Model SA has unapproved roles: {sorted(extra)}"


def test_workbench_sa_roles_and_idle_shutdown_guardrails() -> None:
    extra = _extract_roles(WORKBENCH_TF) - WORKBENCH_SA_ROLES
    assert not extra, f"Workbench SA has unapproved roles: {sorted(extra)}"
    wb_text = WORKBENCH_TF.read_text(encoding="utf-8")
    assert '"idle-shutdown"' in wb_text
    assert '"idle-shutdown-timeout"' in wb_text
    assert 'idle_ttl' in wb_text


def test_deployer_sa_roles_within_allowlist() -> None:
    extra = _extract_roles(CICD_WIF) - DEPLOYER_SA_ROLES
    assert not extra, f"Deployer SA has unapproved roles: {sorted(extra)}"


def test_no_primitive_owner_or_editor_roles() -> None:
    for tf_file in list((REPO / "terraform").rglob("*.tf")) + list((REPO / "cicd").rglob("*.tf")):
        bad = _extract_roles(tf_file) & FORBIDDEN_ROLES
        assert not bad, f"{tf_file.relative_to(REPO)} grants forbidden roles: {sorted(bad)}"


def test_no_long_lived_service_account_keys() -> None:
    all_tf = (
        list((REPO / "terraform").rglob("*.tf"))
        + list((REPO / "cicd").rglob("*.tf"))
        + list((REPO / "connectors").rglob("*.tf"))
    )
    assert all_tf, "Expected Terraform files to audit"
    for tf_file in all_tf:
        assert "google_service_account_key" not in tf_file.read_text(encoding="utf-8"), (
            f"{tf_file.relative_to(REPO)} creates a long-lived SA key — use WIF instead"
        )

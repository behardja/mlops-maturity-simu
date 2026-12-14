"""Shared KFP v2 component package for Vertex AI MLOps training pipelines."""

import os
from collections.abc import Callable
from typing import Any

DEFAULT_COMPONENT_BASE_IMAGE = os.environ.get(
    "COMPONENT_BASE_IMAGE",
    "us-central1-docker.pkg.dev/sandbox-401718/mlops-containers/mlops-components:latest",
)


def kfp_component(**kwargs: Any) -> Callable[[Any], Any]:
    """Apply kfp.dsl.component at compile time; no-op under _KFP_RUNTIME=true."""
    from kfp import dsl

    if hasattr(dsl, "component"):
        kwargs.setdefault("install_kfp_package", False)
        return dsl.component(**kwargs)
    return lambda fn: fn

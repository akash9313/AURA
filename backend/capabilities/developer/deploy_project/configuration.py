"""
deploy_project Capability Configuration.
Defines deployment timeouts, health check paths, build validation, and confirmation rules.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class DeployProjectConfig:
    """Configuration parameters for deploy_project capability."""
    default_provider: str = "vercel"
    deploy_timeout_sec: float = 60.0
    require_clean_repo: bool = True
    run_local_build_validation: bool = True
    confirm_production_deploy: bool = True
    health_check_paths: List[str] = field(default_factory=lambda: ["/", "/health", "/api/health"])

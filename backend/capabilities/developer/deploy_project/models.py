"""
deploy_project Capability Domain Models.
Defines DeploymentState, DeployInputParams, and DeployProjectResult.
"""

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class DeploymentState(Enum):
    """Deployment process state machine."""
    PREPARING = "PREPARING"
    VALIDATING = "VALIDATING"
    BUILDING = "BUILDING"
    AWAITING_CONFIRMATION = "AWAITING_CONFIRMATION"
    DEPLOYING = "DEPLOYING"
    READY = "READY"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


@dataclass
class DeployInputParams:
    """Input parameters for deploying a software project."""
    project_path: Optional[str] = None
    project_name: Optional[str] = None
    deployment_provider: str = "vercel"
    deployment_environment: str = "preview"  # "preview" or "production"
    target_project: Optional[str] = None
    custom_domain: Optional[str] = None
    auto_confirm: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DeployInputParams":
        env_raw = data.get("deployment_environment") or data.get("environment") or ("production" if data.get("production") else "preview")

        return cls(
            project_path=data.get("project_path") or data.get("path") or data.get("directory"),
            project_name=data.get("project_name") or data.get("name"),
            deployment_provider=data.get("deployment_provider") or data.get("provider") or "vercel",
            deployment_environment=str(env_raw).lower(),
            target_project=data.get("target_project") or data.get("target"),
            custom_domain=data.get("custom_domain") or data.get("domain"),
            auto_confirm=bool(data.get("auto_confirm") or data.get("confirm", False)),
        )


@dataclass
class DeployProjectResult:
    """Structured execution result returned by deploy_project capability."""
    project_name: str = ""
    project_path: str = ""
    framework: str = "unknown"
    provider: str = "vercel"
    environment: str = "preview"
    branch: str = "main"
    commit_hash: Optional[str] = None
    deployment_id: Optional[str] = None
    deployment_status: str = DeploymentState.PREPARING.value
    deployment_url: Optional[str] = None
    build_duration: float = 0.0
    deployment_duration: float = 0.0
    verification_status: str = "pending"
    verification_evidence: Dict[str, Any] = field(default_factory=dict)
    error_summary: Optional[str] = None
    recovery_attempts: int = 0
    status: str = "completed"  # "completed", "failed", "confirmation_required", "uncommitted_changes", "build_failed"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_name": self.project_name,
            "project_path": self.project_path,
            "framework": self.framework,
            "provider": self.provider,
            "environment": self.environment,
            "branch": self.branch,
            "commit_hash": self.commit_hash,
            "deployment_id": self.deployment_id,
            "deployment_status": self.deployment_status,
            "deployment_url": self.deployment_url,
            "build_duration": round(self.build_duration, 3),
            "deployment_duration": round(self.deployment_duration, 3),
            "verification_status": self.verification_status,
            "verification_evidence": self.verification_evidence,
            "error_summary": self.error_summary,
            "recovery_attempts": self.recovery_attempts,
            "status": self.status,
        }

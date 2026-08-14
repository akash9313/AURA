"""
release_recovery Capability Domain Models.
Defines ReleaseRecoveryInputParams and ReleaseRecoveryResult.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ReleaseRecoveryInputParams:
    """Input parameters for release_recovery capability."""
    project_path: Optional[str] = None
    release_id: Optional[str] = None
    version: Optional[str] = None
    commit_hash: Optional[str] = None
    deployment_id: Optional[str] = None
    recovery_strategy: Optional[str] = None  # "INSPECT", "ROLLBACK_DEPLOYMENT", "CREATE_REVERT_COMMIT", "RESTORE_SNAPSHOT", "MARK_RELEASE_FAILED"
    target_version: Optional[str] = None
    reason: Optional[str] = None
    require_confirmation: bool = True

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ReleaseRecoveryInputParams":
        strat = data.get("recovery_strategy") or data.get("strategy")
        return cls(
            project_path=data.get("project_path") or data.get("repository_path") or data.get("path") or data.get("directory"),
            release_id=data.get("release_id"),
            version=data.get("version"),
            commit_hash=data.get("commit_hash") or data.get("commit"),
            deployment_id=data.get("deployment_id"),
            recovery_strategy=str(strat).upper() if strat else None,
            target_version=data.get("target_version") or data.get("target"),
            reason=data.get("reason"),
            require_confirmation=bool(data.get("require_confirmation", True)),
        )


@dataclass
class ReleaseRecoveryResult:
    """Structured execution result returned by release_recovery capability."""
    recovery_id: str = ""
    project_name: str = ""
    affected_release: str = ""
    affected_commit: str = ""
    current_state: Dict[str, Any] = field(default_factory=dict)
    target_state: Dict[str, Any] = field(default_factory=dict)
    recovery_strategy: str = "ROLLBACK_DEPLOYMENT"
    deployment_before: Dict[str, Any] = field(default_factory=dict)
    deployment_after: Dict[str, Any] = field(default_factory=dict)
    git_state_before: Dict[str, Any] = field(default_factory=dict)
    git_state_after: Dict[str, Any] = field(default_factory=dict)
    checkpoint_id: str = ""
    health_before: Dict[str, Any] = field(default_factory=dict)
    health_after: Dict[str, Any] = field(default_factory=dict)
    verification_status: str = "VERIFIED"  # "VERIFIED", "PARTIALLY_RECOVERED", "FAILED", "MANUAL_REVIEW_REQUIRED"
    verification_evidence: Dict[str, Any] = field(default_factory=dict)
    remaining_risks: List[str] = field(default_factory=list)
    execution_duration: float = 0.0
    status: str = "completed"  # "completed", "failed", "partially_recovered", "manual_review_required"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "recovery_id": self.recovery_id,
            "project_name": self.project_name,
            "affected_release": self.affected_release,
            "affected_commit": self.affected_commit,
            "current_state": self.current_state,
            "target_state": self.target_state,
            "recovery_strategy": self.recovery_strategy,
            "deployment_before": self.deployment_before,
            "deployment_after": self.deployment_after,
            "git_state_before": self.git_state_before,
            "git_state_after": self.git_state_after,
            "checkpoint_id": self.checkpoint_id,
            "health_before": self.health_before,
            "health_after": self.health_after,
            "verification_status": self.verification_status,
            "verification_evidence": self.verification_evidence,
            "remaining_risks": self.remaining_risks,
            "execution_duration": round(self.execution_duration, 3),
            "status": self.status,
            "error": self.error,
        }

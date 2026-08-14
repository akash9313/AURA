"""
git_push_changes Capability Domain Models.
Defines GitPushInputParams and GitPushResult.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class GitPushInputParams:
    """Input parameters for pushing committed changes to a remote Git repository."""
    repository_path: Optional[str] = None
    remote_name: Optional[str] = "origin"
    branch_name: Optional[str] = None
    set_upstream: bool = False
    require_confirmation: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GitPushInputParams":
        return cls(
            repository_path=data.get("repository_path") or data.get("path") or data.get("directory"),
            remote_name=data.get("remote_name") or data.get("remote") or "origin",
            branch_name=data.get("branch_name") or data.get("branch"),
            set_upstream=bool(data.get("set_upstream") or data.get("u") or False),
            require_confirmation=bool(data.get("require_confirmation") or False),
        )


@dataclass
class GitPushResult:
    """Structured execution result returned by git_push_changes capability."""
    repository_path: str = ""
    remote_name: str = "origin"
    branch: str = "main"
    upstream: Optional[str] = None
    commits_pushed: int = 0
    local_head: Optional[str] = None
    remote_head: Optional[str] = None
    push_duration: float = 0.0
    verification_status: str = "pending"
    verification_evidence: Dict[str, Any] = field(default_factory=dict)
    error_summary: Optional[str] = None
    status: str = "completed"  # "completed", "failed", "confirmation_required", "uncommitted_changes", "behind_remote", "no_commits_to_push"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "repository_path": self.repository_path,
            "remote_name": self.remote_name,
            "branch": self.branch,
            "upstream": self.upstream,
            "commits_pushed": self.commits_pushed,
            "local_head": self.local_head,
            "remote_head": self.remote_head,
            "push_duration": round(self.push_duration, 3),
            "verification_status": self.verification_status,
            "verification_evidence": self.verification_evidence,
            "error_summary": self.error_summary,
            "status": self.status,
        }

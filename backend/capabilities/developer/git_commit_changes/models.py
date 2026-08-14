"""
git_commit_changes Capability Domain Models.
Defines GitCommitInputParams and GitCommitResult.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class GitCommitInputParams:
    """Input parameters for committing changes to a Git repository."""
    repository_path: Optional[str] = None
    commit_message: Optional[str] = None
    files_to_include: Optional[List[str]] = None
    include_all_changes: bool = False
    allow_generated_message: bool = True

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GitCommitInputParams":
        files_inc = data.get("files_to_include") or data.get("files") or data.get("include")
        if isinstance(files_inc, str):
            files_inc = [files_inc]

        return cls(
            repository_path=data.get("repository_path") or data.get("path") or data.get("directory"),
            commit_message=data.get("commit_message") or data.get("message"),
            files_to_include=files_inc,
            include_all_changes=bool(data.get("include_all_changes") or data.get("all") or False),
            allow_generated_message=bool(data.get("allow_generated_message", True)),
        )


@dataclass
class GitCommitResult:
    """Structured execution result returned by git_commit_changes capability."""
    repository_path: str = ""
    branch: str = "main"
    commit_hash: Optional[str] = None
    commit_message: str = ""
    files_committed: List[str] = field(default_factory=list)
    files_excluded: List[str] = field(default_factory=list)
    diff_summary: str = ""
    sensitive_files_detected: List[str] = field(default_factory=list)
    verification_status: str = "pending"
    verification_evidence: Dict[str, Any] = field(default_factory=dict)
    execution_duration: float = 0.0
    status: str = "completed"  # "completed", "failed", "confirmation_required", "no_changes"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "repository_path": self.repository_path,
            "branch": self.branch,
            "commit_hash": self.commit_hash,
            "commit_message": self.commit_message,
            "files_committed": self.files_committed,
            "files_excluded": self.files_excluded,
            "diff_summary": self.diff_summary,
            "sensitive_files_detected": self.sensitive_files_detected,
            "verification_status": self.verification_status,
            "verification_evidence": self.verification_evidence,
            "execution_duration": round(self.execution_duration, 3),
            "status": self.status,
            "error": self.error,
        }

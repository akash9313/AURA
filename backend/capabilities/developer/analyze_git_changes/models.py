"""
analyze_git_changes Capability Domain Models.
Defines GitAnalysisInputParams and GitAnalysisResult.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class GitAnalysisInputParams:
    """Input parameters for analyze_git_changes capability."""
    repository_path: Optional[str] = None
    analysis_scope: str = "WORKTREE"  # "WORKTREE", "STAGED", "UNSTAGED", "COMMIT", "COMMIT_RANGE", "BRANCH_RANGE", "UPSTREAM_RANGE"
    commit_range: Optional[str] = None
    base_branch: Optional[str] = None
    specific_files: Optional[List[str]] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GitAnalysisInputParams":
        scope = data.get("analysis_scope") or data.get("scope") or "WORKTREE"
        files_raw = data.get("specific_files") or data.get("files")
        if isinstance(files_raw, str):
            files_raw = [files_raw]

        return cls(
            repository_path=data.get("repository_path") or data.get("project_path") or data.get("path") or data.get("directory"),
            analysis_scope=str(scope).upper(),
            commit_range=data.get("commit_range") or data.get("commit"),
            base_branch=data.get("base_branch") or data.get("base"),
            specific_files=files_raw,
        )


@dataclass
class GitAnalysisResult:
    """Structured execution result returned by analyze_git_changes capability."""
    repository_path: str = ""
    branch: str = ""
    base_branch: Optional[str] = None
    upstream: Optional[str] = None
    analysis_scope: str = "WORKTREE"
    commit_range: Optional[str] = None
    files_changed: List[str] = field(default_factory=list)
    files_added: List[str] = field(default_factory=list)
    files_modified: List[str] = field(default_factory=list)
    files_deleted: List[str] = field(default_factory=list)
    files_renamed: List[str] = field(default_factory=list)
    lines_added: int = 0
    lines_deleted: int = 0
    file_categories: Dict[str, List[str]] = field(default_factory=dict)
    dependency_changes: List[Dict[str, Any]] = field(default_factory=list)
    api_changes: List[Dict[str, Any]] = field(default_factory=list)
    database_changes: List[Dict[str, Any]] = field(default_factory=list)
    security_findings: List[Dict[str, Any]] = field(default_factory=list)
    risk_level: str = "LOW"  # "LOW", "MEDIUM", "HIGH", "CRITICAL"
    summary: str = ""
    verification_status: str = "VERIFIED"  # "VERIFIED", "FAILED"
    execution_duration: float = 0.0
    status: str = "completed"  # "completed", "failed"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "repository_path": self.repository_path,
            "branch": self.branch,
            "base_branch": self.base_branch,
            "upstream": self.upstream,
            "analysis_scope": self.analysis_scope,
            "commit_range": self.commit_range,
            "files_changed": self.files_changed,
            "files_added": self.files_added,
            "files_modified": self.files_modified,
            "files_deleted": self.files_deleted,
            "files_renamed": self.files_renamed,
            "lines_added": self.lines_added,
            "lines_deleted": self.lines_deleted,
            "file_categories": self.file_categories,
            "dependency_changes": self.dependency_changes,
            "api_changes": self.api_changes,
            "database_changes": self.database_changes,
            "security_findings": self.security_findings,
            "risk_level": self.risk_level,
            "summary": self.summary,
            "verification_status": self.verification_status,
            "execution_duration": round(self.execution_duration, 3),
            "status": self.status,
            "error": self.error,
        }

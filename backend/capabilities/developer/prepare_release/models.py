"""
prepare_release Capability Domain Models.
Defines PrepareReleaseInputParams and ReleaseCandidateResult.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class PrepareReleaseInputParams:
    """Input parameters for prepare_release capability."""
    repository_path: Optional[str] = None
    version: Optional[str] = None
    release_type: Optional[str] = None  # "MAJOR", "MINOR", "PATCH", "CUSTOM"
    branch: Optional[str] = None
    from_ref: Optional[str] = None
    to_ref: Optional[str] = None
    allow_warnings: bool = True

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PrepareReleaseInputParams":
        rtype = data.get("release_type") or data.get("type")
        return cls(
            repository_path=data.get("repository_path") or data.get("project_path") or data.get("path") or data.get("directory"),
            version=data.get("version") or data.get("proposed_version") or data.get("target_version"),
            release_type=str(rtype).upper() if rtype else None,
            branch=data.get("branch"),
            from_ref=data.get("from_ref") or data.get("from"),
            to_ref=data.get("to_ref") or data.get("to"),
            allow_warnings=bool(data.get("allow_warnings", True)),
        )


@dataclass
class ReleaseCandidateResult:
    """Structured Release Candidate execution result returned by prepare_release capability."""
    release_id: str = ""
    project_name: str = ""
    project_path: str = ""
    current_version: str = "0.0.0"
    proposed_version: str = "0.0.0"
    release_type: str = "PATCH"  # "MAJOR", "MINOR", "PATCH", "CUSTOM", "NONE"
    current_branch: str = "main"
    previous_release: Optional[str] = None
    commit_range: str = ""
    commit_count: int = 0
    changed_files: List[str] = field(default_factory=list)
    test_summary: Dict[str, Any] = field(default_factory=dict)
    build_summary: Dict[str, Any] = field(default_factory=dict)
    review_summary: Dict[str, Any] = field(default_factory=dict)
    health_summary: Dict[str, Any] = field(default_factory=dict)
    security_summary: Dict[str, Any] = field(default_factory=dict)
    release_notes: str = ""
    blockers: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    release_readiness: str = "READY"  # "READY", "READY_WITH_WARNINGS", "BLOCKED", "VERSION_DECISION_REQUIRED", "NO_RELEASE_REQUIRED"
    execution_duration: float = 0.0
    status: str = "completed"  # "completed", "failed"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "release_id": self.release_id,
            "project_name": self.project_name,
            "project_path": self.project_path,
            "current_version": self.current_version,
            "proposed_version": self.proposed_version,
            "release_type": self.release_type,
            "current_branch": self.current_branch,
            "previous_release": self.previous_release,
            "commit_range": self.commit_range,
            "commit_count": self.commit_count,
            "changed_files": self.changed_files,
            "test_summary": self.test_summary,
            "build_summary": self.build_summary,
            "review_summary": self.review_summary,
            "health_summary": self.health_summary,
            "security_summary": self.security_summary,
            "release_notes": self.release_notes,
            "blockers": self.blockers,
            "warnings": self.warnings,
            "release_readiness": self.release_readiness,
            "execution_duration": round(self.execution_duration, 3),
            "status": self.status,
            "error": self.error,
        }

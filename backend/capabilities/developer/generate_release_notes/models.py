"""
generate_release_notes Capability Domain Models.
Defines ReleaseNotesInputParams and ReleaseNotesResult.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ReleaseNotesInputParams:
    """Input parameters for generate_release_notes capability."""
    repository_path: Optional[str] = None
    from_ref: Optional[str] = None
    to_ref: Optional[str] = None
    tag: Optional[str] = None
    branch: Optional[str] = None
    commit_range: Optional[str] = None
    release_version: str = "v1.0.0"
    output_format: str = "markdown"  # "markdown", "plain_text", "json", "changelog"
    output_path: Optional[str] = None
    include_breaking_changes: bool = True
    include_dependency_changes: bool = True
    include_security_changes: bool = True
    user_mode: str = "preview"  # "preview", "generate", "update_changelog"

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ReleaseNotesInputParams":
        fmt = data.get("output_format") or data.get("format") or "markdown"
        mode = data.get("user_mode") or data.get("mode") or "preview"
        version = data.get("release_version") or data.get("version") or "v1.0.0"

        return cls(
            repository_path=data.get("repository_path") or data.get("project_path") or data.get("path") or data.get("directory"),
            from_ref=data.get("from_ref") or data.get("from"),
            to_ref=data.get("to_ref") or data.get("to"),
            tag=data.get("tag"),
            branch=data.get("branch"),
            commit_range=data.get("commit_range") or data.get("range"),
            release_version=str(version),
            output_format=str(fmt).lower(),
            output_path=data.get("output_path") or data.get("file"),
            include_breaking_changes=bool(data.get("include_breaking_changes", True)),
            include_dependency_changes=bool(data.get("include_dependency_changes", True)),
            include_security_changes=bool(data.get("include_security_changes", True)),
            user_mode=str(mode).lower(),
        )


@dataclass
class ReleaseNotesResult:
    """Structured execution result returned by generate_release_notes capability."""
    repository_path: str = ""
    from_ref: Optional[str] = None
    to_ref: Optional[str] = None
    release_version: str = "v1.0.0"
    commit_count: int = 0
    files_changed: List[str] = field(default_factory=list)
    features: List[Dict[str, Any]] = field(default_factory=list)
    bug_fixes: List[Dict[str, Any]] = field(default_factory=list)
    improvements: List[Dict[str, Any]] = field(default_factory=list)
    performance_changes: List[Dict[str, Any]] = field(default_factory=list)
    security_changes: List[Dict[str, Any]] = field(default_factory=list)
    breaking_changes: List[Dict[str, Any]] = field(default_factory=list)
    dependency_changes: List[Dict[str, Any]] = field(default_factory=list)
    documentation_changes: List[Dict[str, Any]] = field(default_factory=list)
    generated_notes: str = ""
    output_path: Optional[str] = None
    verification_status: str = "VERIFIED"  # "VERIFIED", "FAILED"
    execution_duration: float = 0.0
    status: str = "completed"  # "completed", "failed"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "repository_path": self.repository_path,
            "from_ref": self.from_ref,
            "to_ref": self.to_ref,
            "release_version": self.release_version,
            "commit_count": self.commit_count,
            "files_changed": self.files_changed,
            "features": self.features,
            "bug_fixes": self.bug_fixes,
            "improvements": self.improvements,
            "performance_changes": self.performance_changes,
            "security_changes": self.security_changes,
            "breaking_changes": self.breaking_changes,
            "dependency_changes": self.dependency_changes,
            "documentation_changes": self.documentation_changes,
            "generated_notes": self.generated_notes,
            "output_path": self.output_path,
            "verification_status": self.verification_status,
            "execution_duration": round(self.execution_duration, 3),
            "status": self.status,
            "error": self.error,
        }

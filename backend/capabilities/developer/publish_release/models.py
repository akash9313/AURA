"""
publish_release Capability Domain Models.
Defines PublishReleaseInputParams and PublishReleaseResult.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class PublishReleaseInputParams:
    """Input parameters for publish_release capability."""
    project_path: Optional[str] = None
    release_id: Optional[str] = None
    version: Optional[str] = None
    release_candidate: Optional[Dict[str, Any]] = None
    provider: str = "github"
    release_type: Optional[str] = None
    tag_name: Optional[str] = None
    release_title: Optional[str] = None
    release_notes: Optional[str] = None
    artifacts: List[str] = field(default_factory=list)
    draft: bool = False
    prerelease: bool = False
    confirm: bool = True

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PublishReleaseInputParams":
        cand = data.get("release_candidate") or data.get("candidate")
        arts = data.get("artifacts") or []
        if isinstance(arts, str):
            arts = [arts]

        return cls(
            project_path=data.get("project_path") or data.get("repository_path") or data.get("path") or data.get("directory"),
            release_id=data.get("release_id"),
            version=data.get("version"),
            release_candidate=cand if isinstance(cand, dict) else None,
            provider=str(data.get("provider") or "github").lower(),
            release_type=data.get("release_type"),
            tag_name=data.get("tag_name") or data.get("tag"),
            release_title=data.get("release_title") or data.get("title"),
            release_notes=data.get("release_notes") or data.get("notes"),
            artifacts=arts,
            draft=bool(data.get("draft", False)),
            prerelease=bool(data.get("prerelease", False)),
            confirm=bool(data.get("confirm", True)),
        )


@dataclass
class PublishReleaseResult:
    """Structured execution result returned by publish_release capability."""
    release_id: str = ""
    project_name: str = ""
    repository: str = ""
    version: str = ""
    release_type: str = "PATCH"
    commit_hash: str = ""
    tag_name: str = ""
    provider: str = "github"
    release_id_remote: Optional[str] = None
    release_url: Optional[str] = None
    artifacts_uploaded: List[str] = field(default_factory=list)
    release_status: str = "PUBLISHED"  # "PUBLISHED", "DRAFT", "BLOCKED", "STALE", "CANCELLED"
    verification_status: str = "VERIFIED"  # "VERIFIED", "FAILED"
    verification_evidence: Dict[str, Any] = field(default_factory=dict)
    execution_duration: float = 0.0
    status: str = "completed"  # "completed", "failed", "blocked"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "release_id": self.release_id,
            "project_name": self.project_name,
            "repository": self.repository,
            "version": self.version,
            "release_type": self.release_type,
            "commit_hash": self.commit_hash,
            "tag_name": self.tag_name,
            "provider": self.provider,
            "release_id_remote": self.release_id_remote,
            "release_url": self.release_url,
            "artifacts_uploaded": self.artifacts_uploaded,
            "release_status": self.release_status,
            "verification_status": self.verification_status,
            "verification_evidence": self.verification_evidence,
            "execution_duration": round(self.execution_duration, 3),
            "status": self.status,
            "error": self.error,
        }

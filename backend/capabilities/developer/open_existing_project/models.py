"""
open_existing_project Capability Domain Models.
Defines OpenProjectInputParams, ProjectMetadata, ProjectCandidate, and OpenProjectResult.
"""

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class OpenProjectInputParams:
    """Input parameters for opening an existing project."""
    project_name: Optional[str] = None
    absolute_path: Optional[str] = None
    relative_path: Optional[str] = None
    workspace_path: Optional[str] = None
    project_type: Optional[str] = None
    preferred_editor: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OpenProjectInputParams":
        return cls(
            project_name=data.get("project_name") or data.get("name") or data.get("query"),
            absolute_path=data.get("absolute_path") or data.get("path"),
            relative_path=data.get("relative_path"),
            workspace_path=data.get("workspace_path") or data.get("workspace"),
            project_type=data.get("project_type") or data.get("type"),
            preferred_editor=data.get("preferred_editor") or data.get("editor"),
        )


@dataclass
class ProjectMetadata:
    """Detected metadata for a project directory."""
    project_name: str
    root_path: str
    project_type: str = "generic"
    git_repository: bool = False
    git_path: Optional[str] = None
    package_manager: Optional[str] = None
    primary_language: str = "unknown"
    framework: Optional[str] = None
    config_files: List[str] = field(default_factory=list)
    last_modified: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_name": self.project_name,
            "root_path": self.root_path,
            "project_type": self.project_type,
            "git_repository": self.git_repository,
            "git_path": self.git_path,
            "package_manager": self.package_manager,
            "primary_language": self.primary_language,
            "framework": self.framework,
            "config_files": self.config_files,
            "last_modified": self.last_modified,
        }


@dataclass
class ProjectCandidate:
    """Candidate match when multiple matching projects are discovered."""
    project_name: str
    path: str
    project_type: str
    last_modified: float
    git_repository: bool

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_name": self.project_name,
            "path": self.path,
            "project_type": self.project_type,
            "last_modified": self.last_modified,
            "git_repository": self.git_repository,
        }


@dataclass
class OpenProjectResult:
    """Structured execution result returned by open_existing_project capability."""
    project_name: str = ""
    project_path: str = ""
    project_type: str = "unknown"
    editor: str = "none"
    editor_process_id: Optional[int] = None
    git_repository: bool = False
    verification_status: str = "pending"
    verification_evidence: Dict[str, Any] = field(default_factory=dict)
    execution_duration: float = 0.0
    recovery_attempts: int = 0
    status: str = "completed"
    candidates: List[ProjectCandidate] = field(default_factory=list)
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_name": self.project_name,
            "project_path": self.project_path,
            "project_type": self.project_type,
            "editor": self.editor,
            "editor_process_id": self.editor_process_id,
            "git_repository": self.git_repository,
            "verification_status": self.verification_status,
            "verification_evidence": self.verification_evidence,
            "execution_duration": round(self.execution_duration, 3),
            "recovery_attempts": self.recovery_attempts,
            "status": self.status,
            "candidates": [c.to_dict() for c in self.candidates],
            "error": self.error,
        }

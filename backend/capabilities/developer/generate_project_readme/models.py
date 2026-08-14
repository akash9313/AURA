"""
generate_project_readme Capability Domain Models.
Defines GenerateReadmeInputParams and GenerateReadmeResult.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class GenerateReadmeInputParams:
    """Input parameters for generating or updating project README.md documentation."""
    project_path: Optional[str] = None
    project_name: Optional[str] = None
    mode: str = "create"  # "create", "update", "regenerate", "preview"
    output_path: str = "README.md"
    overwrite: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GenerateReadmeInputParams":
        mode_val = data.get("mode") or ("preview" if data.get("preview") else "create")
        return cls(
            project_path=data.get("project_path") or data.get("path") or data.get("directory"),
            project_name=data.get("project_name") or data.get("name"),
            mode=str(mode_val).lower(),
            output_path=data.get("output_path") or data.get("output") or "README.md",
            overwrite=bool(data.get("overwrite") or False),
        )


@dataclass
class GenerateReadmeResult:
    """Structured execution result returned by generate_project_readme capability."""
    project_name: str = ""
    project_path: str = ""
    readme_path: str = "README.md"
    mode: str = "create"
    sections_generated: List[str] = field(default_factory=list)
    sections_updated: List[str] = field(default_factory=list)
    technologies_detected: List[str] = field(default_factory=list)
    files_analyzed: List[str] = field(default_factory=list)
    changes_summary: str = ""
    readme_content: Optional[str] = None
    verification_status: str = "pending"
    verification_evidence: Dict[str, Any] = field(default_factory=dict)
    execution_duration: float = 0.0
    status: str = "completed"  # "completed", "failed", "preview_ready"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_name": self.project_name,
            "project_path": self.project_path,
            "readme_path": self.readme_path,
            "mode": self.mode,
            "sections_generated": self.sections_generated,
            "sections_updated": self.sections_updated,
            "technologies_detected": self.technologies_detected,
            "files_analyzed": self.files_analyzed,
            "changes_summary": self.changes_summary,
            "readme_content": self.readme_content,
            "verification_status": self.verification_status,
            "verification_evidence": self.verification_evidence,
            "execution_duration": round(self.execution_duration, 3),
            "status": self.status,
            "error": self.error,
        }

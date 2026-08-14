"""
generate_code_changes Capability Domain Models.
Defines GenerateCodeInputParams, ChangePlan, and GenerateCodeResult.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class GenerateCodeInputParams:
    """Input parameters for implementing software changes in a project."""
    requested_change: str
    project_path: Optional[str] = None
    target_files: Optional[List[str]] = None
    technology: Optional[str] = None
    implementation_constraints: Optional[List[str]] = None
    test_requirement: bool = True
    preview: bool = False
    auto_confirm: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GenerateCodeInputParams":
        target = data.get("target_files") or data.get("files") or data.get("target")
        if isinstance(target, str):
            target = [target]

        constraints = data.get("implementation_constraints") or data.get("constraints")
        if isinstance(constraints, str):
            constraints = [constraints]

        return cls(
            requested_change=data.get("requested_change") or data.get("change") or data.get("prompt") or "",
            project_path=data.get("project_path") or data.get("path") or data.get("directory"),
            target_files=target,
            technology=data.get("technology") or data.get("framework"),
            implementation_constraints=constraints,
            test_requirement=bool(data.get("test_requirement", True)),
            preview=bool(data.get("preview", False)),
            auto_confirm=bool(data.get("auto_confirm", False)),
        )


@dataclass
class ChangePlan:
    """Structured architectural plan before code generation."""
    goal: str
    files_to_create: List[str] = field(default_factory=list)
    files_to_modify: List[str] = field(default_factory=list)
    files_to_delete: List[str] = field(default_factory=list)
    dependencies_required: List[str] = field(default_factory=list)
    architecture_impact: str = "low"
    risk_level: str = "low"  # "low", "medium", "high"
    confidence: float = 0.90


@dataclass
class GenerateCodeResult:
    """Structured execution result returned by generate_code_changes capability."""
    project_name: str = ""
    project_path: str = ""
    requested_change: str = ""
    files_created: List[str] = field(default_factory=list)
    files_modified: List[str] = field(default_factory=list)
    files_deleted: List[str] = field(default_factory=list)
    dependencies_required: List[str] = field(default_factory=list)
    patch_summary: str = ""
    tests_run: List[str] = field(default_factory=list)
    validation_results: Dict[str, Any] = field(default_factory=dict)
    verification_evidence: Dict[str, Any] = field(default_factory=dict)
    risk_level: str = "low"
    confidence: float = 0.90
    rollback_available: bool = False
    execution_duration: float = 0.0
    status: str = "completed"  # "completed", "failed", "preview_ready", "confirmation_required", "clarification_required", "dependency_required"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_name": self.project_name,
            "project_path": self.project_path,
            "requested_change": self.requested_change,
            "files_created": self.files_created,
            "files_modified": self.files_modified,
            "files_deleted": self.files_deleted,
            "dependencies_required": self.dependencies_required,
            "patch_summary": self.patch_summary,
            "tests_run": self.tests_run,
            "validation_results": self.validation_results,
            "verification_evidence": self.verification_evidence,
            "risk_level": self.risk_level,
            "confidence": round(self.confidence, 2),
            "rollback_available": self.rollback_available,
            "execution_duration": round(self.execution_duration, 3),
            "status": self.status,
            "error": self.error,
        }

"""
debug_project Capability Domain Models.
Defines DiagnosticReport, PatchRecord, FixPlan, DebugInputParams, and DebugProjectResult.
"""

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class DiagnosticReport:
    """Structured diagnostic representation of a detected project error."""
    error_id: str = field(default_factory=lambda: f"err_{uuid.uuid4().hex[:8]}")
    error_type: str = "unknown_error"
    message: str = ""
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    column_number: Optional[int] = None
    stack_trace: str = ""
    command: str = ""
    environment: str = "local"
    likely_root_cause: str = ""
    evidence: Dict[str, Any] = field(default_factory=dict)
    confidence_score: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "error_id": self.error_id,
            "error_type": self.error_type,
            "message": self.message,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "column_number": self.column_number,
            "stack_trace": self.stack_trace,
            "command": self.command,
            "environment": self.environment,
            "likely_root_cause": self.likely_root_cause,
            "evidence": self.evidence,
            "confidence_score": round(self.confidence_score, 2),
        }


@dataclass
class PatchRecord:
    """Record of a file modification patch applied to code."""
    file_path: str
    before_state: str
    after_state: str
    reason: str
    diagnosis_id: str
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "file_path": self.file_path,
            "reason": self.reason,
            "diagnosis_id": self.diagnosis_id,
            "timestamp": self.timestamp,
        }


@dataclass
class FixPlan:
    """Structured plan outlining proposed code repairs."""
    diagnosis_id: str
    proposed_change: str
    affected_files: List[str]
    expected_result: str
    verification_method: str
    risk_level: str = "low"  # "low", "medium", "high"
    patches: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "diagnosis_id": self.diagnosis_id,
            "proposed_change": self.proposed_change,
            "affected_files": self.affected_files,
            "expected_result": self.expected_result,
            "verification_method": self.verification_method,
            "risk_level": self.risk_level,
            "patches": self.patches,
        }


@dataclass
class DebugInputParams:
    """Input parameters for debugging a project."""
    project_path: Optional[str] = None
    project_name: Optional[str] = None
    problem_description: Optional[str] = None
    auto_apply: bool = True

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DebugInputParams":
        return cls(
            project_path=data.get("project_path") or data.get("path") or data.get("directory"),
            project_name=data.get("project_name") or data.get("name"),
            problem_description=data.get("problem_description") or data.get("description") or data.get("error"),
            auto_apply=bool(data.get("auto_apply", True)),
        )


@dataclass
class DebugProjectResult:
    """Structured execution result returned by debug_project capability."""
    project_name: str = ""
    project_path: str = ""
    problem_description: str = ""
    diagnosis: Optional[DiagnosticReport] = None
    root_cause: str = ""
    confidence: float = 0.0
    modified_files: List[str] = field(default_factory=list)
    patch_summary: str = ""
    tests_run: List[str] = field(default_factory=list)
    test_results: Dict[str, Any] = field(default_factory=dict)
    verification_evidence: Dict[str, Any] = field(default_factory=dict)
    recovery_attempts: int = 0
    git_checkpoint: Optional[str] = None
    execution_duration: float = 0.0
    status: str = "completed"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_name": self.project_name,
            "project_path": self.project_path,
            "problem_description": self.problem_description,
            "diagnosis": self.diagnosis.to_dict() if self.diagnosis else None,
            "root_cause": self.root_cause,
            "confidence": round(self.confidence, 2),
            "modified_files": self.modified_files,
            "patch_summary": self.patch_summary,
            "tests_run": self.tests_run,
            "test_results": self.test_results,
            "verification_evidence": self.verification_evidence,
            "recovery_attempts": self.recovery_attempts,
            "git_checkpoint": self.git_checkpoint,
            "execution_duration": round(self.execution_duration, 3),
            "status": self.status,
            "error": self.error,
        }

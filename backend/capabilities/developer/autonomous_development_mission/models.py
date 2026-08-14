"""
autonomous_development_mission Capability Domain Models.
Defines MissionRequirement, MissionPlan, MissionInputParams, and MissionResult.
"""

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class MissionRequirement:
    """Analyzed mission requirement details."""
    goal: str
    acceptance_criteria: List[str] = field(default_factory=list)
    affected_files: List[str] = field(default_factory=list)
    required_dependencies: List[str] = field(default_factory=list)
    risk_level: str = "LOW"  # "LOW", "MEDIUM", "HIGH"
    confidence: float = 0.90
    is_ambiguous: bool = False
    clarification_prompt: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "goal": self.goal,
            "acceptance_criteria": self.acceptance_criteria,
            "affected_files": self.affected_files,
            "required_dependencies": self.required_dependencies,
            "risk_level": self.risk_level,
            "confidence": round(self.confidence, 2),
            "is_ambiguous": self.is_ambiguous,
            "clarification_prompt": self.clarification_prompt,
        }


@dataclass
class MissionPlan:
    """Structured mission plan."""
    mission_id: str
    goal: str
    steps: List[str] = field(default_factory=list)
    expected_files: List[str] = field(default_factory=list)
    risk: str = "LOW"
    confidence: float = 0.90

    def to_dict(self) -> Dict[str, Any]:
        return {
            "mission_id": self.mission_id,
            "goal": self.goal,
            "steps": self.steps,
            "expected_files": self.expected_files,
            "risk": self.risk,
            "confidence": round(self.confidence, 2),
        }


@dataclass
class MissionInputParams:
    """Input parameters for autonomous development mission."""
    request: str
    project_path: Optional[str] = None
    approval_policy: str = "automatic"  # "automatic", "confirm_before_modify", "preview_only"
    required_dependencies: Optional[List[str]] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MissionInputParams":
        req = data.get("request") or data.get("instruction") or data.get("task") or data.get("goal") or "Run development mission"
        deps_raw = data.get("required_dependencies") or data.get("dependencies")
        if isinstance(deps_raw, str):
            deps_raw = [deps_raw]

        return cls(
            request=str(req),
            project_path=data.get("project_path") or data.get("path") or data.get("directory"),
            approval_policy=str(data.get("approval_policy") or data.get("policy") or "automatic").lower(),
            required_dependencies=deps_raw,
        )


@dataclass
class MissionResult:
    """Structured execution result returned by autonomous_development_mission capability."""
    mission_id: str = ""
    project_name: str = ""
    project_path: str = ""
    original_request: str = ""
    goal: str = ""
    acceptance_criteria: List[str] = field(default_factory=list)
    completed_steps: List[str] = field(default_factory=list)
    failed_steps: List[str] = field(default_factory=list)
    modified_files: List[str] = field(default_factory=list)
    dependencies_changed: List[str] = field(default_factory=list)
    test_summary: Dict[str, Any] = field(default_factory=dict)
    repair_summary: Dict[str, Any] = field(default_factory=dict)
    review_summary: Dict[str, Any] = field(default_factory=dict)
    health_before: str = "HEALTHY"
    health_after: str = "HEALTHY"
    verification_evidence: Dict[str, Any] = field(default_factory=dict)
    snapshots: List[str] = field(default_factory=list)
    execution_duration: float = 0.0
    final_status: str = "SUCCESS"  # "SUCCESS", "SUCCESS_WITH_WARNINGS", "WAITING_FOR_USER", "FAILED", "CANCELLED", "MISSION_LIMIT_REACHED", "UNSUPPORTED"
    final_report: str = ""
    status: str = "completed"  # "completed", "failed"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "mission_id": self.mission_id,
            "project_name": self.project_name,
            "project_path": self.project_path,
            "original_request": self.original_request,
            "goal": self.goal,
            "acceptance_criteria": self.acceptance_criteria,
            "completed_steps": self.completed_steps,
            "failed_steps": self.failed_steps,
            "modified_files": self.modified_files,
            "dependencies_changed": self.dependencies_changed,
            "test_summary": self.test_summary,
            "repair_summary": self.repair_summary,
            "review_summary": self.review_summary,
            "health_before": self.health_before,
            "health_after": self.health_after,
            "verification_evidence": self.verification_evidence,
            "snapshots": self.snapshots,
            "execution_duration": round(self.execution_duration, 3),
            "final_status": self.final_status,
            "final_report": self.final_report,
            "status": self.status,
            "error": self.error,
        }

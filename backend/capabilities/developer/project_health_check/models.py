"""
project_health_check Capability Domain Models.
Defines HealthFinding, HealthCheckInputParams, and ProjectHealthResult.
"""

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class HealthFinding:
    """Detailed finding produced by health assessment."""
    finding_id: str
    severity: str  # "CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"
    category: str  # "dependency", "configuration", "environment", "git", "test", "build", "security"
    title: str
    description: str
    evidence: str = ""
    recommendation: str = ""
    confidence: float = 0.90

    def to_dict(self) -> Dict[str, Any]:
        return {
            "finding_id": self.finding_id,
            "severity": self.severity,
            "category": self.category,
            "title": self.title,
            "description": self.description,
            "evidence": self.evidence,
            "recommendation": self.recommendation,
            "confidence": round(self.confidence, 2),
        }


@dataclass
class HealthCheckInputParams:
    """Input parameters for project health assessment."""
    project_path: Optional[str] = None
    check_build: bool = False
    check_tests: bool = True
    severity_threshold: str = "INFO"

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HealthCheckInputParams":
        return cls(
            project_path=data.get("project_path") or data.get("path") or data.get("directory"),
            check_build=bool(data.get("check_build", False)),
            check_tests=bool(data.get("check_tests", True)),
            severity_threshold=str(data.get("severity_threshold") or "INFO").upper(),
        )


@dataclass
class ProjectHealthResult:
    """Structured execution result returned by project_health_check capability."""
    project_name: str = ""
    project_path: str = ""
    project_type: str = "generic"
    technology_stack: List[str] = field(default_factory=list)
    health_status: str = "HEALTHY"  # "HEALTHY", "HEALTHY_WITH_WARNINGS", "DEGRADED", "UNHEALTHY", "UNKNOWN"
    health_score: int = 100  # 0 - 100
    dimension_scores: Dict[str, int] = field(default_factory=dict)
    critical_findings: List[Dict[str, Any]] = field(default_factory=list)
    warnings: List[Dict[str, Any]] = field(default_factory=list)
    passed_checks: List[str] = field(default_factory=list)
    skipped_checks: List[str] = field(default_factory=list)
    recommended_actions: List[str] = field(default_factory=list)
    deployment_readiness: str = "READY"  # "READY", "READY_WITH_WARNINGS", "NOT_READY", "NOT_CHECKED"
    execution_duration: float = 0.0
    status: str = "completed"  # "completed", "failed"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_name": self.project_name,
            "project_path": self.project_path,
            "project_type": self.project_type,
            "technology_stack": self.technology_stack,
            "health_status": self.health_status,
            "health_score": self.health_score,
            "dimension_scores": self.dimension_scores,
            "critical_findings": self.critical_findings,
            "warnings": self.warnings,
            "passed_checks": self.passed_checks,
            "skipped_checks": self.skipped_checks,
            "recommended_actions": self.recommended_actions,
            "deployment_readiness": self.deployment_readiness,
            "execution_duration": round(self.execution_duration, 3),
            "status": self.status,
            "error": self.error,
        }

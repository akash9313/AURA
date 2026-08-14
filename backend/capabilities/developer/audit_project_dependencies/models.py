"""
audit_project_dependencies Capability Domain Models.
Defines DependencyFinding, AuditInputParams, and DependencyAuditResult.
"""

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class DependencyFinding:
    """Detailed finding produced by dependency audit."""
    finding_id: str
    severity: str  # "CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"
    category: str  # "missing", "unused", "conflict", "lockfile", "security", "outdated", "bloat"
    package: str
    description: str
    evidence: str = ""
    impact: str = ""
    recommendation: str = ""
    confidence: float = 0.90

    def to_dict(self) -> Dict[str, Any]:
        return {
            "finding_id": self.finding_id,
            "severity": self.severity,
            "category": self.category,
            "package": self.package,
            "description": self.description,
            "evidence": self.evidence,
            "impact": self.impact,
            "recommendation": self.recommendation,
            "confidence": round(self.confidence, 2),
        }


@dataclass
class AuditInputParams:
    """Input parameters for dependency audit."""
    project_path: Optional[str] = None
    include_dev: bool = True
    check_vulnerabilities: bool = True

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuditInputParams":
        return cls(
            project_path=data.get("project_path") or data.get("path") or data.get("directory"),
            include_dev=bool(data.get("include_dev", True)),
            check_vulnerabilities=bool(data.get("check_vulnerabilities", True)),
        )


@dataclass
class DependencyAuditResult:
    """Structured execution result returned by audit_project_dependencies capability."""
    project_name: str = ""
    project_path: str = ""
    package_manager: str = "npm"
    dependency_count: int = 0
    direct_dependency_count: int = 0
    transitive_dependency_count: int = 0
    missing_dependencies: List[Dict[str, Any]] = field(default_factory=list)
    unused_dependencies: List[Dict[str, Any]] = field(default_factory=list)
    version_conflicts: List[Dict[str, Any]] = field(default_factory=list)
    lockfile_issues: List[Dict[str, Any]] = field(default_factory=list)
    security_findings: List[Dict[str, Any]] = field(default_factory=list)
    outdated_dependencies: List[Dict[str, Any]] = field(default_factory=list)
    health_status: str = "HEALTHY"  # "HEALTHY", "HEALTHY_WITH_WARNINGS", "DEGRADED", "UNHEALTHY", "UNKNOWN"
    recommendations: List[str] = field(default_factory=list)
    execution_duration: float = 0.0
    status: str = "completed"  # "completed", "failed"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_name": self.project_name,
            "project_path": self.project_path,
            "package_manager": self.package_manager,
            "dependency_count": self.dependency_count,
            "direct_dependency_count": self.direct_dependency_count,
            "transitive_dependency_count": self.transitive_dependency_count,
            "missing_dependencies": self.missing_dependencies,
            "unused_dependencies": self.unused_dependencies,
            "version_conflicts": self.version_conflicts,
            "lockfile_issues": self.lockfile_issues,
            "security_findings": self.security_findings,
            "outdated_dependencies": self.outdated_dependencies,
            "health_status": self.health_status,
            "recommendations": self.recommendations,
            "execution_duration": round(self.execution_duration, 3),
            "status": self.status,
            "error": self.error,
        }

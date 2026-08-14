"""
review_code_changes Capability Domain Models.
Defines ReviewFinding, ReviewInputParams, and ReviewCodeResult.
"""

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ReviewFinding:
    """Detailed finding produced by code review analysis."""
    finding_id: str
    severity: str  # "CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"
    category: str  # "security", "correctness", "edge_case", "error_handling", "type_safety", "performance", "maintainability", "testing_gap", "architecture"
    title: str
    description: str
    file: str
    line: Optional[int] = None
    evidence: str = ""
    impact: str = ""
    recommendation: str = ""
    confidence: float = 0.90

    def to_dict(self) -> Dict[str, Any]:
        return {
            "finding_id": self.finding_id,
            "severity": self.severity,
            "category": self.category,
            "title": self.title,
            "description": self.description,
            "file": self.file,
            "line": self.line,
            "evidence": self.evidence,
            "impact": self.impact,
            "recommendation": self.recommendation,
            "confidence": round(self.confidence, 2),
        }


@dataclass
class ReviewInputParams:
    """Input parameters for reviewing code changes."""
    project_path: Optional[str] = None
    repository_path: Optional[str] = None
    specific_files: Optional[List[str]] = None
    commit_hash: Optional[str] = None
    commit_range: Optional[str] = None
    review_scope: str = "working_tree"  # "working_tree", "staged", "latest_commit", "commit_range", "specific_files"
    severity_threshold: str = "INFO"

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ReviewInputParams":
        files_raw = data.get("specific_files") or data.get("files")
        if isinstance(files_raw, str):
            files_raw = [files_raw]

        return cls(
            project_path=data.get("project_path") or data.get("path") or data.get("directory"),
            repository_path=data.get("repository_path") or data.get("repo"),
            specific_files=files_raw,
            commit_hash=data.get("commit_hash") or data.get("commit"),
            commit_range=data.get("commit_range"),
            review_scope=str(data.get("review_scope") or data.get("scope") or "working_tree").lower(),
            severity_threshold=str(data.get("severity_threshold") or "INFO").upper(),
        )


@dataclass
class ReviewCodeResult:
    """Structured execution result returned by review_code_changes capability."""
    repository_path: str = ""
    review_scope: str = "working_tree"
    files_reviewed: List[str] = field(default_factory=list)
    findings: List[Dict[str, Any]] = field(default_factory=list)
    test_analysis: Dict[str, Any] = field(default_factory=dict)
    static_analysis: Dict[str, Any] = field(default_factory=dict)
    security_analysis: Dict[str, Any] = field(default_factory=dict)
    overall_risk: str = "LOW"  # "LOW", "MEDIUM", "HIGH", "CRITICAL"
    release_readiness: str = "READY"  # "READY", "READY_WITH_WARNINGS", "NOT_READY"
    review_confidence: float = 0.95
    execution_duration: float = 0.0
    status: str = "completed"  # "completed", "failed"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "repository_path": self.repository_path,
            "review_scope": self.review_scope,
            "files_reviewed": self.files_reviewed,
            "findings": self.findings,
            "test_analysis": self.test_analysis,
            "static_analysis": self.static_analysis,
            "security_analysis": self.security_analysis,
            "overall_risk": self.overall_risk,
            "release_readiness": self.release_readiness,
            "review_confidence": round(self.review_confidence, 2),
            "execution_duration": round(self.execution_duration, 3),
            "status": self.status,
            "error": self.error,
        }

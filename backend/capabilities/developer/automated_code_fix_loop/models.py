"""
automated_code_fix_loop Capability Domain Models.
Defines AttemptRecord, FixLoopInputParams, and FixLoopResult.
"""

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class AttemptRecord:
    """Record detailing a single repair attempt in the code fix loop."""
    attempt_id: str
    attempt_number: int
    diagnosis: Dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0
    affected_files: List[str] = field(default_factory=list)
    patch_summary: str = ""
    snapshot_id: str = ""
    review_result: Dict[str, Any] = field(default_factory=dict)
    tests_before: Dict[str, Any] = field(default_factory=dict)
    tests_after: Dict[str, Any] = field(default_factory=dict)
    verification_result: Dict[str, Any] = field(default_factory=dict)
    status: str = "FAILED"  # "SUCCEEDED", "FAILED", "REGRESSION", "ROLLBACK", "CANCELLED"
    rollback_result: Optional[Dict[str, Any]] = None
    duration: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "attempt_id": self.attempt_id,
            "attempt_number": self.attempt_number,
            "diagnosis": self.diagnosis,
            "confidence": round(self.confidence, 2),
            "affected_files": self.affected_files,
            "patch_summary": self.patch_summary,
            "snapshot_id": self.snapshot_id,
            "review_result": self.review_result,
            "tests_before": self.tests_before,
            "tests_after": self.tests_after,
            "verification_result": self.verification_result,
            "status": self.status,
            "rollback_result": self.rollback_result,
            "duration": round(self.duration, 3),
        }


@dataclass
class FixLoopInputParams:
    """Input parameters for automated code fix loop."""
    project_path: Optional[str] = None
    max_attempts: int = 3
    max_execution_time: int = 300
    policy_mode: str = "automatic"  # "automatic", "confirm_before_modify", "preview_only"
    target_error: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FixLoopInputParams":
        return cls(
            project_path=data.get("project_path") or data.get("path") or data.get("directory"),
            max_attempts=int(data.get("max_attempts") or 3),
            max_execution_time=int(data.get("max_execution_time") or 300),
            policy_mode=str(data.get("policy_mode") or data.get("mode") or "automatic").lower(),
            target_error=data.get("target_error") or data.get("error"),
        )


@dataclass
class FixLoopResult:
    """Structured execution result returned by automated_code_fix_loop capability."""
    project_name: str = ""
    project_path: str = ""
    initial_status: str = "FAILED"
    final_status: str = "SUCCESS"  # "SUCCESS", "ALREADY_HEALTHY", "MAX_ATTEMPTS_REACHED", "TIMEOUT", "MANUAL_REVIEW_REQUIRED", "UNSUPPORTED_FAILURE", "REGRESSION", "FAILED", "CANCELLED"
    attempts: List[Dict[str, Any]] = field(default_factory=list)
    successful_attempt: Optional[Dict[str, Any]] = None
    modified_files: List[str] = field(default_factory=list)
    total_changes: int = 0
    initial_failures: int = 0
    final_failures: int = 0
    tests_before: Dict[str, Any] = field(default_factory=dict)
    tests_after: Dict[str, Any] = field(default_factory=dict)
    review_summary: Dict[str, Any] = field(default_factory=dict)
    snapshots_created: List[str] = field(default_factory=list)
    rollbacks_performed: int = 0
    execution_duration: float = 0.0
    status: str = "completed"  # "completed", "failed"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_name": self.project_name,
            "project_path": self.project_path,
            "initial_status": self.initial_status,
            "final_status": self.final_status,
            "attempts": self.attempts,
            "successful_attempt": self.successful_attempt,
            "modified_files": self.modified_files,
            "total_changes": self.total_changes,
            "initial_failures": self.initial_failures,
            "final_failures": self.final_failures,
            "tests_before": self.tests_before,
            "tests_after": self.tests_after,
            "review_summary": self.review_summary,
            "snapshots_created": self.snapshots_created,
            "rollbacks_performed": self.rollbacks_performed,
            "execution_duration": round(self.execution_duration, 3),
            "status": self.status,
            "error": self.error,
        }

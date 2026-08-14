"""
run_project_tests Capability Domain Models.
Defines TestFailureDetail, RunTestsInputParams, and RunTestsResult.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class TestFailureDetail:
    """Detailed information for a failed test case."""
    test_name: str
    file: Optional[str] = None
    line: Optional[int] = None
    failure_type: str = "AssertionError"
    error_message: str = ""
    stack_trace: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "test_name": self.test_name,
            "file": self.file,
            "line": self.line,
            "failure_type": self.failure_type,
            "error_message": self.error_message,
            "stack_trace": self.stack_trace,
        }


@dataclass
class RunTestsInputParams:
    """Input parameters for running project tests."""
    project_path: Optional[str] = None
    test_scope: str = "all"  # "all", "unit", "integration", "specific_file", "changed_files"
    specific_files: Optional[List[str]] = None
    changed_files: Optional[List[str]] = None
    timeout_seconds: int = 300

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RunTestsInputParams":
        files_raw = data.get("specific_files") or data.get("files")
        if isinstance(files_raw, str):
            files_raw = [files_raw]

        changed_raw = data.get("changed_files")
        if isinstance(changed_raw, str):
            changed_raw = [changed_raw]

        return cls(
            project_path=data.get("project_path") or data.get("path") or data.get("directory"),
            test_scope=str(data.get("test_scope") or data.get("scope") or "all").lower(),
            specific_files=files_raw,
            changed_files=changed_raw,
            timeout_seconds=int(data.get("timeout_seconds") or 300),
        )


@dataclass
class RunTestsResult:
    """Structured execution result returned by run_project_tests capability."""
    project_name: str = ""
    project_path: str = ""
    framework: str = "generic"
    test_framework: str = "unittest"
    test_scope: str = "all"
    command: str = ""
    tests_discovered: int = 0
    tests_run: int = 0
    tests_passed: int = 0
    tests_failed: int = 0
    tests_skipped: int = 0
    failures: List[Dict[str, Any]] = field(default_factory=list)
    coverage: Optional[Dict[str, Any]] = None
    duration: float = 0.0
    execution_duration: float = 0.0
    verification_status: str = "verified"  # "verified", "passed_scope", "failed"
    status: str = "completed"  # "completed", "failed", "timed_out", "cancelled"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_name": self.project_name,
            "project_path": self.project_path,
            "framework": self.framework,
            "test_framework": self.test_framework,
            "test_scope": self.test_scope,
            "command": self.command,
            "tests_discovered": self.tests_discovered,
            "tests_run": self.tests_run,
            "tests_passed": self.tests_passed,
            "tests_failed": self.tests_failed,
            "tests_skipped": self.tests_skipped,
            "failures": self.failures,
            "coverage": self.coverage,
            "duration": round(self.duration, 3),
            "execution_duration": round(self.execution_duration, 3),
            "verification_status": self.verification_status,
            "status": self.status,
            "error": self.error,
        }

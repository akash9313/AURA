"""
run_project Capability Domain Models.
Defines ProcessState, RunProjectInputParams, and RunProjectResult.
"""

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional


class ProcessState(Enum):
    """Process execution states for run_project capability."""
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    READY = "READY"
    FAILED = "FAILED"
    STOPPING = "STOPPING"
    STOPPED = "STOPPED"
    CRASHED = "CRASHED"


@dataclass
class RunProjectInputParams:
    """Input parameters for running a software project."""
    project_path: Optional[str] = None
    project_name: Optional[str] = None
    project_type: Optional[str] = None
    preferred_package_manager: Optional[str] = None
    preferred_run_mode: Optional[str] = None
    preferred_port: Optional[int] = None
    background_mode: bool = True

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RunProjectInputParams":
        return cls(
            project_path=data.get("project_path") or data.get("path") or data.get("directory"),
            project_name=data.get("project_name") or data.get("name"),
            project_type=data.get("project_type") or data.get("type"),
            preferred_package_manager=data.get("preferred_package_manager") or data.get("package_manager"),
            preferred_run_mode=data.get("preferred_run_mode") or data.get("mode"),
            preferred_port=int(data["preferred_port"]) if data.get("preferred_port") else None,
            background_mode=bool(data.get("background_mode", True)),
        )


@dataclass
class RunProjectResult:
    """Structured execution result returned by run_project capability."""
    project_name: str = ""
    project_path: str = ""
    project_type: str = "unknown"
    package_manager: Optional[str] = None
    command: str = ""
    process_id: Optional[int] = None
    status: str = ProcessState.STARTING.value
    port: Optional[int] = None
    url: Optional[str] = None
    startup_duration: float = 0.0
    stdout_summary: str = ""
    stderr_summary: str = ""
    verification_status: str = "pending"
    verification_evidence: Dict[str, Any] = field(default_factory=dict)
    recovery_attempts: int = 0
    exit_code: Optional[int] = None
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_name": self.project_name,
            "project_path": self.project_path,
            "project_type": self.project_type,
            "package_manager": self.package_manager,
            "command": self.command,
            "process_id": self.process_id,
            "status": self.status,
            "port": self.port,
            "url": self.url,
            "startup_duration": round(self.startup_duration, 3),
            "stdout_summary": self.stdout_summary,
            "stderr_summary": self.stderr_summary,
            "verification_status": self.verification_status,
            "verification_evidence": self.verification_evidence,
            "recovery_attempts": self.recovery_attempts,
            "exit_code": self.exit_code,
            "error": self.error,
        }

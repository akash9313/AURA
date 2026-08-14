"""
install_project_dependency Capability Domain Models.
Defines DependencyInstallState, InstallDependencyInputParams, and InstallDependencyResult.
"""

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional


class DependencyInstallState(Enum):
    """Process execution states for dependency installation capability."""
    PREPARING = "PREPARING"
    INSTALLING = "INSTALLING"
    VERIFYING = "VERIFYING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


@dataclass
class InstallDependencyInputParams:
    """Input parameters for installing a project dependency."""
    package_name: str
    package_version: Optional[str] = None
    project_path: Optional[str] = None
    project_name: Optional[str] = None
    dependency_type: str = "runtime"  # "runtime", "dev", "optional"
    package_manager: Optional[str] = None
    is_dev_dependency: bool = False
    is_optional_dependency: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InstallDependencyInputParams":
        dev_flag = bool(data.get("is_dev_dependency") or data.get("development_dependency_flag") or data.get("dev", False))
        opt_flag = bool(data.get("is_optional_dependency") or data.get("optional_dependency_flag") or False)
        dep_type = data.get("dependency_type") or ("dev" if dev_flag else ("optional" if opt_flag else "runtime"))

        return cls(
            package_name=data.get("package_name") or data.get("package") or data.get("dependency", ""),
            package_version=data.get("package_version") or data.get("version"),
            project_path=data.get("project_path") or data.get("path") or data.get("directory"),
            project_name=data.get("project_name") or data.get("name"),
            dependency_type=dep_type,
            package_manager=data.get("package_manager") or data.get("manager"),
            is_dev_dependency=dev_flag,
            is_optional_dependency=opt_flag,
        )


@dataclass
class InstallDependencyResult:
    """Structured execution result returned by install_project_dependency capability."""
    project_name: str = ""
    project_path: str = ""
    package_name: str = ""
    requested_version: Optional[str] = None
    installed_version: Optional[str] = None
    package_manager: str = "unknown"
    dependency_type: str = "runtime"
    command_type: str = ""
    status: str = DependencyInstallState.PREPARING.value
    installation_duration: float = 0.0
    configuration_changed: bool = False
    lockfile_changed: bool = False
    verification_status: str = "pending"
    verification_evidence: Dict[str, Any] = field(default_factory=dict)
    error_summary: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_name": self.project_name,
            "project_path": self.project_path,
            "package_name": self.package_name,
            "requested_version": self.requested_version,
            "installed_version": self.installed_version,
            "package_manager": self.package_manager,
            "dependency_type": self.dependency_type,
            "command_type": self.command_type,
            "status": self.status,
            "installation_duration": round(self.installation_duration, 3),
            "configuration_changed": self.configuration_changed,
            "lockfile_changed": self.lockfile_changed,
            "verification_status": self.verification_status,
            "verification_evidence": self.verification_evidence,
            "error_summary": self.error_summary,
        }

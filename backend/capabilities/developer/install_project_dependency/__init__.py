"""
AURA `install_project_dependency` Capability Subsystem (`backend/capabilities/developer/install_project_dependency/`).
Safely installs software project dependencies across npm, yarn, pnpm, bun, pip, poetry, uv, and flutter package managers.
"""

from capabilities.developer.install_project_dependency.capability import InstallProjectDependencyCapability
from capabilities.developer.install_project_dependency.command_builder import CommandBuilder, UnsafePackageNameError
from capabilities.developer.install_project_dependency.configuration import InstallDependencyConfig
from capabilities.developer.install_project_dependency.dependency_resolver import (
    DependencyConflictError,
    DependencyResolver,
)
from capabilities.developer.install_project_dependency.events import InstallDependencyEvent
from capabilities.developer.install_project_dependency.models import (
    DependencyInstallState,
    InstallDependencyInputParams,
    InstallDependencyResult,
)
from capabilities.developer.install_project_dependency.package_manager import PackageManagerDetector
from capabilities.developer.install_project_dependency.process_manager import InstallProcessManager
from capabilities.developer.install_project_dependency.service import InstallDependencyService
from capabilities.developer.install_project_dependency.verifier import DependencyVerifier

__all__ = [
    "InstallProjectDependencyCapability",
    "InstallDependencyService",
    "PackageManagerDetector",
    "DependencyResolver",
    "CommandBuilder",
    "InstallProcessManager",
    "DependencyVerifier",
    "InstallDependencyConfig",
    "InstallDependencyInputParams",
    "InstallDependencyResult",
    "DependencyInstallState",
    "InstallDependencyEvent",
    "UnsafePackageNameError",
    "DependencyConflictError",
]

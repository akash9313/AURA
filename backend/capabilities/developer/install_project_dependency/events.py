"""
install_project_dependency Capability Events.
Published to EventBus during dependency installation lifecycle.
"""

from enum import Enum


class InstallDependencyEvent(Enum):
    """Event definitions for install_project_dependency capability."""
    CAPABILITY_STARTED = "capability_started"
    PROJECT_ANALYSIS_STARTED = "project_analysis_started"
    PACKAGE_MANAGER_DETECTED = "package_manager_detected"
    DEPENDENCY_CHECK_STARTED = "dependency_check_started"
    DEPENDENCY_INSTALL_STARTED = "dependency_install_started"
    DEPENDENCY_INSTALL_PROGRESS = "dependency_install_progress"
    DEPENDENCY_INSTALL_FAILED = "dependency_install_failed"
    DEPENDENCY_VERIFICATION_STARTED = "dependency_verification_started"
    DEPENDENCY_VERIFIED = "dependency_verified"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

"""
deploy_project Capability Events.
Published to EventBus during deployment workflow execution lifecycle.
"""

from enum import Enum


class DeployProjectEvent(Enum):
    """Event definitions for deploy_project capability."""
    CAPABILITY_STARTED = "capability_started"
    DEPLOYMENT_VALIDATION_STARTED = "deployment_validation_started"
    PROJECT_VALIDATED = "project_validated"
    BUILD_STARTED = "build_started"
    BUILD_COMPLETED = "build_completed"
    BUILD_FAILED = "build_failed"
    DEPLOYMENT_CONFIRMATION_REQUIRED = "deployment_confirmation_required"
    DEPLOYMENT_STARTED = "deployment_started"
    DEPLOYMENT_PROGRESS = "deployment_progress"
    DEPLOYMENT_FAILED = "deployment_failed"
    DEPLOYMENT_READY = "deployment_ready"
    DEPLOYMENT_VERIFICATION_STARTED = "deployment_verification_started"
    DEPLOYMENT_VERIFIED = "deployment_verified"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

"""
release_recovery Capability Events.
Published to EventBus during resolution, recovery planning, confirmation, checkpointing, recovery execution, verification, and completion lifecycle.
"""

from enum import Enum


class ReleaseRecoveryEvent(Enum):
    """Event definitions for release_recovery capability."""
    CAPABILITY_STARTED = "capability_started"
    RELEASE_RESOLVED = "release_resolved"
    RECOVERY_ANALYSIS_STARTED = "recovery_analysis_started"
    RECOVERY_PLAN_CREATED = "recovery_plan_created"
    RECOVERY_CONFIRMATION_REQUIRED = "recovery_confirmation_required"
    RECOVERY_CHECKPOINT_CREATED = "recovery_checkpoint_created"
    DEPLOYMENT_ROLLBACK_STARTED = "deployment_rollback_started"
    DEPLOYMENT_ROLLBACK_COMPLETED = "deployment_rollback_completed"
    GIT_RECOVERY_STARTED = "git_recovery_started"
    GIT_RECOVERY_COMPLETED = "git_recovery_completed"
    SNAPSHOT_RECOVERY_STARTED = "snapshot_recovery_started"
    SNAPSHOT_RECOVERY_COMPLETED = "snapshot_recovery_completed"
    RECOVERY_VERIFICATION_STARTED = "recovery_verification_started"
    RECOVERY_VERIFIED = "recovery_verified"
    RECOVERY_PARTIAL = "recovery_partial"
    RECOVERY_FAILED = "recovery_failed"
    MANUAL_REVIEW_REQUIRED = "manual_review_required"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

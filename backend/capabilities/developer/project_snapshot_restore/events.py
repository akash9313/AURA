"""
project_snapshot_restore Capability Events.
Published to EventBus during snapshot creation, conflict detection, restore execution, and verification lifecycle.
"""

from enum import Enum


class SnapshotEvent(Enum):
    """Event definitions for project_snapshot_restore capability."""
    CAPABILITY_STARTED = "capability_started"
    SNAPSHOT_ANALYSIS_STARTED = "snapshot_analysis_started"
    SNAPSHOT_CREATED = "snapshot_created"
    SNAPSHOT_VERIFICATION_STARTED = "snapshot_verification_started"
    SNAPSHOT_VERIFIED = "snapshot_verified"
    RESTORE_ANALYSIS_STARTED = "restore_analysis_started"
    RESTORE_CONFLICT_DETECTED = "restore_conflict_detected"
    RESTORE_CONFIRMATION_REQUIRED = "restore_confirmation_required"
    RESTORE_STARTED = "restore_started"
    RESTORE_COMPLETED = "restore_completed"
    RESTORE_VERIFICATION_STARTED = "restore_verification_started"
    RESTORE_VERIFIED = "restore_verified"
    RESTORE_FAILED = "restore_failed"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

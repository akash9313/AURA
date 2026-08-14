"""
git_push_changes Capability Events.
Published to EventBus during Git push workflow execution lifecycle.
"""

from enum import Enum


class GitPushEvent(Enum):
    """Event definitions for git_push_changes capability."""
    CAPABILITY_STARTED = "capability_started"
    REPOSITORY_RESOLVED = "repository_resolved"
    REMOTE_RESOLVED = "remote_resolved"
    BRANCH_RESOLVED = "branch_resolved"
    REMOTE_STATE_ANALYZED = "remote_state_analyzed"
    PUSH_CONFIRMATION_REQUIRED = "push_confirmation_required"
    PUSH_STARTED = "push_started"
    PUSH_PROGRESS = "push_progress"
    PUSH_FAILED = "push_failed"
    REMOTE_STATE_VERIFICATION_STARTED = "remote_state_verification_started"
    PUSH_VERIFIED = "push_verified"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

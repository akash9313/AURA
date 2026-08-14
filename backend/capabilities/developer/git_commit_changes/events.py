"""
git_commit_changes Capability Events.
Published to EventBus during Git commit workflow execution lifecycle.
"""

from enum import Enum


class GitCommitEvent(Enum):
    """Event definitions for git_commit_changes capability."""
    CAPABILITY_STARTED = "capability_started"
    REPOSITORY_RESOLVED = "repository_resolved"
    GIT_STATUS_ANALYZED = "git_status_analyzed"
    DIFF_ANALYZED = "diff_analyzed"
    SENSITIVE_FILE_DETECTED = "sensitive_file_detected"
    COMMIT_CONFIRMATION_REQUIRED = "commit_confirmation_required"
    FILES_STAGED = "files_staged"
    COMMIT_STARTED = "commit_started"
    COMMIT_CREATED = "commit_created"
    COMMIT_VERIFICATION_STARTED = "commit_verification_started"
    COMMIT_VERIFIED = "commit_verified"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

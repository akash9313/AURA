"""
generate_release_notes Capability Events.
Published to EventBus during range resolution, git history analysis, classification, notes generation, verification, writing, and completion lifecycle.
"""

from enum import Enum


class ReleaseNotesEvent(Enum):
    """Event definitions for generate_release_notes capability."""
    CAPABILITY_STARTED = "capability_started"
    RELEASE_RANGE_RESOLVED = "release_range_resolved"
    GIT_HISTORY_ANALYZED = "git_history_analyzed"
    CHANGES_CLASSIFIED = "changes_classified"
    BREAKING_CHANGES_ANALYZED = "breaking_changes_analyzed"
    SECURITY_CHANGES_ANALYZED = "security_changes_analyzed"
    RELEASE_NOTES_GENERATION_STARTED = "release_notes_generation_started"
    RELEASE_NOTES_GENERATED = "release_notes_generated"
    RELEASE_NOTES_VERIFICATION_STARTED = "release_notes_verification_started"
    RELEASE_NOTES_VERIFIED = "release_notes_verified"
    RELEASE_NOTES_WRITTEN = "release_notes_written"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

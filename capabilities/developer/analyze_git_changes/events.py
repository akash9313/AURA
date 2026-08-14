from enum import Enum


class GitAnalysisEvent(Enum):
    CAPABILITY_STARTED = "capability_started"
    REPOSITORY_RESOLVED = "repository_resolved"
    GIT_STATE_ANALYZED = "git_state_analyzed"
    DIFF_COLLECTION_STARTED = "diff_collection_started"
    DIFF_COLLECTION_COMPLETED = "diff_collection_completed"
    FILES_CLASSIFIED = "files_classified"
    DEPENDENCY_CHANGES_DETECTED = "dependency_changes_detected"
    API_CHANGES_DETECTED = "api_changes_detected"
    SECURITY_CHANGE_DETECTED = "security_change_detected"
    CHANGE_SUMMARY_GENERATED = "change_summary_generated"
    CHANGE_VERIFICATION_STARTED = "change_verification_started"
    CHANGE_VERIFIED = "change_verified"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

from enum import Enum


class OpenProjectEvent(Enum):
    CAPABILITY_STARTED = "capability_started"
    PROJECT_SEARCH_STARTED = "project_search_started"
    PROJECT_FOUND = "project_found"
    EDITOR_LAUNCH_STARTED = "editor_launch_started"
    EDITOR_READY = "editor_ready"
    PROJECT_VERIFICATION_STARTED = "project_verification_started"
    PROJECT_VERIFIED = "project_verified"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

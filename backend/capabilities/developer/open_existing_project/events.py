"""
open_existing_project Capability Events.
Published to EventBus during open_existing_project capability execution lifecycle.
"""

from enum import Enum


class OpenProjectEvent(Enum):
    """Event definitions for open_existing_project capability."""
    CAPABILITY_STARTED = "capability_started"
    PROJECT_SEARCH_STARTED = "project_search_started"
    PROJECT_FOUND = "project_found"
    EDITOR_LAUNCH_STARTED = "editor_launch_started"
    EDITOR_READY = "editor_ready"
    PROJECT_VERIFICATION_STARTED = "project_verification_started"
    PROJECT_VERIFIED = "project_verified"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

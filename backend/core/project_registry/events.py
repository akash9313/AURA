"""
project_registry Subsystem Events.
Published to EventBus during project registration, resolution, environment management, and verification lifecycle.
"""

from enum import Enum


class ProjectRegistryEvent(Enum):
    """Event definitions for project_registry capability."""
    CAPABILITY_STARTED = "capability_started"
    PROJECT_REGISTRATION_STARTED = "project_registration_started"
    PROJECT_REGISTERED = "project_registered"
    PROJECT_UPDATED = "project_updated"
    PROJECT_UNREGISTERED = "project_unregistered"
    PROJECT_RESOLUTION_STARTED = "project_resolution_started"
    PROJECT_RESOLVED = "project_resolved"
    PROJECT_RESOLUTION_AMBIGUOUS = "project_resolution_ambiguous"
    PROJECT_VERIFICATION_STARTED = "project_verification_started"
    PROJECT_VERIFIED = "project_verified"
    PROJECT_MARKED_MISSING = "project_marked_missing"
    DEFAULT_PROJECT_CHANGED = "default_project_changed"
    ENVIRONMENT_REGISTERED = "environment_registered"
    ENVIRONMENT_UPDATED = "environment_updated"
    ENVIRONMENT_REMOVED = "environment_removed"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

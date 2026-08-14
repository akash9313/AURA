"""
publish_release Capability Events.
Published to EventBus during candidate resolution, validation, confirmation, tagging, publishing, artifact uploading, verification, and completion lifecycle.
"""

from enum import Enum


class PublishReleaseEvent(Enum):
    """Event definitions for publish_release capability."""
    CAPABILITY_STARTED = "capability_started"
    RELEASE_CANDIDATE_RESOLVED = "release_candidate_resolved"
    RELEASE_VALIDATION_STARTED = "release_validation_started"
    RELEASE_VALIDATED = "release_validated"
    RELEASE_BLOCKED = "release_blocked"
    RELEASE_CONFIRMATION_REQUIRED = "release_confirmation_required"
    TAG_CREATION_STARTED = "tag_creation_started"
    TAG_CREATED = "tag_created"
    TAG_VERIFIED = "tag_verified"
    RELEASE_PUBLISH_STARTED = "release_publish_started"
    RELEASE_PUBLISHED = "release_published"
    ARTIFACT_UPLOAD_STARTED = "artifact_upload_started"
    ARTIFACT_UPLOAD_COMPLETED = "artifact_upload_completed"
    RELEASE_VERIFICATION_STARTED = "release_verification_started"
    RELEASE_VERIFIED = "release_verified"
    RELEASE_VERIFICATION_FAILED = "release_verification_failed"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

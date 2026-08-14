"""
AURA `publish_release` Capability Subsystem (`backend/capabilities/developer/publish_release/`).
Publishes an already validated release candidate to remote providers (GitHub Releases) with candidate validation, stale HEAD checks, tag collision safety, artifact uploading, and verification.
"""

from capabilities.developer.publish_release.artifact_manager import ArtifactManager
from capabilities.developer.publish_release.capability import PublishReleaseCapability
from capabilities.developer.publish_release.configuration import PublishReleaseConfig
from capabilities.developer.publish_release.events import PublishReleaseEvent
from capabilities.developer.publish_release.github_provider import GitHubReleaseProvider
from capabilities.developer.publish_release.models import PublishReleaseInputParams, PublishReleaseResult
from capabilities.developer.publish_release.provider import ReleaseProvider
from capabilities.developer.publish_release.publisher import ReleasePublisher
from capabilities.developer.publish_release.release_validator import PublishReleaseValidator
from capabilities.developer.publish_release.service import PublishReleaseService
from capabilities.developer.publish_release.verifier import PublishReleaseVerifier

__all__ = [
    "PublishReleaseCapability",
    "PublishReleaseService",
    "ReleaseProvider",
    "GitHubReleaseProvider",
    "PublishReleaseValidator",
    "ArtifactManager",
    "ReleasePublisher",
    "PublishReleaseVerifier",
    "PublishReleaseConfig",
    "PublishReleaseInputParams",
    "PublishReleaseResult",
    "PublishReleaseEvent",
]

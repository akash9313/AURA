"""
PublishReleaseCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for publish_release.
"""

from typing import Any, Dict, Optional

from capabilities.developer.publish_release.configuration import PublishReleaseConfig
from capabilities.developer.publish_release.models import PublishReleaseResult
from capabilities.developer.publish_release.service import PublishReleaseService


class PublishReleaseCapability:
    """
    Capability handler wrapping PublishReleaseService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[PublishReleaseConfig] = None,
        memory_service: Any = None,
    ):
        self.service = PublishReleaseService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> PublishReleaseResult:
        """
        Execute publish_release capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    project_path, release_id, version, release_candidate, provider,
                    release_type, tag_name, release_title, release_notes, artifacts, draft, prerelease, confirm.

        Returns:
            PublishReleaseResult payload.
        """
        return await self.service.execute_publish_release(inputs)

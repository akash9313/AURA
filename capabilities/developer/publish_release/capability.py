from typing import Any, Dict, Optional

from capabilities.developer.publish_release.configuration import PublishReleaseConfig
from capabilities.developer.publish_release.models import PublishReleaseResult
from capabilities.developer.publish_release.service import PublishReleaseService


class PublishReleaseCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[PublishReleaseConfig] = None,
        memory_service: Any = None,
    ):
        self.service = PublishReleaseService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> PublishReleaseResult:
        return await self.service.execute_publish_release(inputs)

from typing import Any, Dict, Optional

from capabilities.developer.prepare_release.configuration import PrepareReleaseConfig
from capabilities.developer.prepare_release.models import ReleaseCandidateResult
from capabilities.developer.prepare_release.service import PrepareReleaseService


class PrepareReleaseCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[PrepareReleaseConfig] = None,
        memory_service: Any = None,
    ):
        self.service = PrepareReleaseService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> ReleaseCandidateResult:
        return await self.service.execute_prepare_release(inputs)

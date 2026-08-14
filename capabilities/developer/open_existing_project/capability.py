from typing import Any, Dict, Optional

from capabilities.developer.open_existing_project.configuration import OpenProjectConfig
from capabilities.developer.open_existing_project.models import OpenProjectResult
from capabilities.developer.open_existing_project.service import OpenExistingProjectService


class OpenExistingProjectCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[OpenProjectConfig] = None,
        memory_service: Any = None,
    ):
        self.service = OpenExistingProjectService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> OpenProjectResult:
        return await self.service.execute_open_project(inputs)

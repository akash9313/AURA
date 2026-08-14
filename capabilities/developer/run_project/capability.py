from typing import Any, Dict, Optional

from capabilities.developer.run_project.configuration import RunProjectConfig
from capabilities.developer.run_project.models import RunProjectResult
from capabilities.developer.run_project.service import ProjectRunnerService


class RunProjectCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[RunProjectConfig] = None,
        memory_service: Any = None,
    ):
        self.service = ProjectRunnerService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> RunProjectResult:
        return await self.service.execute_run_project(inputs)

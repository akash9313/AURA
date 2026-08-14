from typing import Any, Dict, Optional

from capabilities.developer.project_health_check.configuration import HealthCheckConfig
from capabilities.developer.project_health_check.models import ProjectHealthResult
from capabilities.developer.project_health_check.service import ProjectHealthCheckService


class ProjectHealthCheckCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[HealthCheckConfig] = None,
        memory_service: Any = None,
    ):
        self.service = ProjectHealthCheckService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> ProjectHealthResult:
        return await self.service.execute_health_check(inputs)

from typing import Any, Dict, Optional

from capabilities.developer.autonomous_development_mission.configuration import MissionConfig
from capabilities.developer.autonomous_development_mission.models import MissionResult
from capabilities.developer.autonomous_development_mission.service import AutonomousDevelopmentMissionService


class AutonomousDevelopmentMissionCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[MissionConfig] = None,
        memory_service: Any = None,
    ):
        self.service = AutonomousDevelopmentMissionService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> MissionResult:
        return await self.service.execute_mission(inputs)

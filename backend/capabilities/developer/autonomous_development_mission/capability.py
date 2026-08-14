"""
AutonomousDevelopmentMissionCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for autonomous_development_mission.
"""

from typing import Any, Dict, Optional

from capabilities.developer.autonomous_development_mission.configuration import MissionConfig
from capabilities.developer.autonomous_development_mission.models import MissionResult
from capabilities.developer.autonomous_development_mission.service import AutonomousDevelopmentMissionService


class AutonomousDevelopmentMissionCapability:
    """
    Capability handler wrapping AutonomousDevelopmentMissionService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[MissionConfig] = None,
        memory_service: Any = None,
    ):
        self.service = AutonomousDevelopmentMissionService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> MissionResult:
        """
        Execute autonomous_development_mission capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    request, project_path, approval_policy, required_dependencies.

        Returns:
            MissionResult payload.
        """
        return await self.service.execute_mission(inputs)

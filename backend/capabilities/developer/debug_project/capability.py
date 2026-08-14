"""
DebugProjectCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for debug_project.
"""

from typing import Any, Dict, Optional

from capabilities.developer.debug_project.configuration import DebugProjectConfig
from capabilities.developer.debug_project.models import DebugProjectResult
from capabilities.developer.debug_project.service import DebugProjectService


class DebugProjectCapability:
    """
    Capability handler wrapping DebugProjectService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[DebugProjectConfig] = None,
        memory_service: Any = None,
    ):
        self.service = DebugProjectService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> DebugProjectResult:
        """
        Execute debug_project capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    project_path, project_name, problem_description, auto_apply.

        Returns:
            DebugProjectResult payload.
        """
        return await self.service.execute_debug_project(inputs)

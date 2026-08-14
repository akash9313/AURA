"""
OpenExistingProjectCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for open_existing_project.
"""

from typing import Any, Dict, Optional

from capabilities.developer.open_existing_project.configuration import OpenProjectConfig
from capabilities.developer.open_existing_project.models import OpenProjectResult
from capabilities.developer.open_existing_project.service import OpenExistingProjectService


class OpenExistingProjectCapability:
    """
    Capability handler wrapping OpenExistingProjectService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[OpenProjectConfig] = None,
        memory_service: Any = None,
    ):
        self.service = OpenExistingProjectService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> OpenProjectResult:
        """
        Execute open_existing_project capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    project_name, absolute_path, relative_path, workspace_path,
                    project_type, preferred_editor.

        Returns:
            OpenProjectResult payload.
        """
        return await self.service.execute_open_project(inputs)

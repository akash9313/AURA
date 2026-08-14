"""
RunProjectCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for run_project.
"""

from typing import Any, Dict, Optional

from capabilities.developer.run_project.configuration import RunProjectConfig
from capabilities.developer.run_project.models import RunProjectResult
from capabilities.developer.run_project.service import ProjectRunnerService


class RunProjectCapability:
    """
    Capability handler wrapping ProjectRunnerService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[RunProjectConfig] = None,
        memory_service: Any = None,
    ):
        self.service = ProjectRunnerService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> RunProjectResult:
        """
        Execute run_project capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    project_path, project_name, project_type,
                    preferred_package_manager, preferred_run_mode,
                    preferred_port, background_mode.

        Returns:
            RunProjectResult payload.
        """
        return await self.service.execute_run_project(inputs)

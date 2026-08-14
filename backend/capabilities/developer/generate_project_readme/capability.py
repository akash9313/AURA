"""
GenerateProjectReadmeCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for generate_project_readme.
"""

from typing import Any, Dict, Optional

from capabilities.developer.generate_project_readme.configuration import GenerateReadmeConfig
from capabilities.developer.generate_project_readme.models import GenerateReadmeResult
from capabilities.developer.generate_project_readme.service import GenerateReadmeService


class GenerateProjectReadmeCapability:
    """
    Capability handler wrapping GenerateReadmeService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[GenerateReadmeConfig] = None,
        memory_service: Any = None,
    ):
        self.service = GenerateReadmeService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> GenerateReadmeResult:
        """
        Execute generate_project_readme capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    project_path, project_name, mode, output_path, overwrite.

        Returns:
            GenerateReadmeResult payload.
        """
        return await self.service.execute_generate_readme(inputs)

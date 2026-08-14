"""
GenerateCodeChangesCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for generate_code_changes.
"""

from typing import Any, Dict, Optional

from capabilities.developer.generate_code_changes.configuration import GenerateCodeConfig
from capabilities.developer.generate_code_changes.models import GenerateCodeResult
from capabilities.developer.generate_code_changes.service import GenerateCodeChangesService


class GenerateCodeChangesCapability:
    """
    Capability handler wrapping GenerateCodeChangesService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[GenerateCodeConfig] = None,
        memory_service: Any = None,
    ):
        self.service = GenerateCodeChangesService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> GenerateCodeResult:
        """
        Execute generate_code_changes capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    project_path, requested_change, target_files, technology,
                    implementation_constraints, test_requirement, preview, auto_confirm.

        Returns:
            GenerateCodeResult payload.
        """
        return await self.service.execute_generate_code(inputs)

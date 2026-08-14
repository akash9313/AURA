"""
RunProjectTestsCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for run_project_tests.
"""

from typing import Any, Dict, Optional

from capabilities.developer.run_project_tests.configuration import RunTestsConfig
from capabilities.developer.run_project_tests.models import RunTestsResult
from capabilities.developer.run_project_tests.service import RunProjectTestsService


class RunProjectTestsCapability:
    """
    Capability handler wrapping RunProjectTestsService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[RunTestsConfig] = None,
        memory_service: Any = None,
    ):
        self.service = RunProjectTestsService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> RunTestsResult:
        """
        Execute read-only run_project_tests capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    project_path, test_scope, specific_files, changed_files, timeout_seconds.

        Returns:
            RunTestsResult payload.
        """
        return await self.service.execute_run_tests(inputs)

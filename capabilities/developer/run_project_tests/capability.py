from typing import Any, Dict, Optional

from capabilities.developer.run_project_tests.configuration import RunTestsConfig
from capabilities.developer.run_project_tests.models import RunTestsResult
from capabilities.developer.run_project_tests.service import RunProjectTestsService


class RunProjectTestsCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[RunTestsConfig] = None,
        memory_service: Any = None,
    ):
        self.service = RunProjectTestsService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> RunTestsResult:
        return await self.service.execute_run_tests(inputs)

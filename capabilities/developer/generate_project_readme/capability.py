from typing import Any, Dict, Optional

from capabilities.developer.generate_project_readme.configuration import GenerateReadmeConfig
from capabilities.developer.generate_project_readme.models import GenerateReadmeResult
from capabilities.developer.generate_project_readme.service import GenerateReadmeService


class GenerateProjectReadmeCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[GenerateReadmeConfig] = None,
        memory_service: Any = None,
    ):
        self.service = GenerateReadmeService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> GenerateReadmeResult:
        return await self.service.execute_generate_readme(inputs)

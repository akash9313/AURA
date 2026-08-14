from typing import Any, Dict, Optional

from capabilities.developer.generate_code_changes.configuration import GenerateCodeConfig
from capabilities.developer.generate_code_changes.models import GenerateCodeResult
from capabilities.developer.generate_code_changes.service import GenerateCodeChangesService


class GenerateCodeChangesCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[GenerateCodeConfig] = None,
        memory_service: Any = None,
    ):
        self.service = GenerateCodeChangesService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> GenerateCodeResult:
        return await self.service.execute_generate_code(inputs)

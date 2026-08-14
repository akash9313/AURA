from typing import Any, Dict, Optional

from capabilities.developer.automated_code_fix_loop.configuration import FixLoopConfig
from capabilities.developer.automated_code_fix_loop.models import FixLoopResult
from capabilities.developer.automated_code_fix_loop.service import AutomatedCodeFixLoopService


class AutomatedCodeFixLoopCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[FixLoopConfig] = None,
        memory_service: Any = None,
    ):
        self.service = AutomatedCodeFixLoopService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> FixLoopResult:
        return await self.service.execute_fix_loop(inputs)

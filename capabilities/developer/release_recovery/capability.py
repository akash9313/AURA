from typing import Any, Dict, Optional

from capabilities.developer.release_recovery.configuration import ReleaseRecoveryConfig
from capabilities.developer.release_recovery.models import ReleaseRecoveryResult
from capabilities.developer.release_recovery.service import ReleaseRecoveryService


class ReleaseRecoveryCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[ReleaseRecoveryConfig] = None,
        memory_service: Any = None,
    ):
        self.service = ReleaseRecoveryService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> ReleaseRecoveryResult:
        return await self.service.execute_release_recovery(inputs)

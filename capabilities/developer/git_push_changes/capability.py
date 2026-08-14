from typing import Any, Dict, Optional

from capabilities.developer.git_push_changes.configuration import GitPushConfig
from capabilities.developer.git_push_changes.models import GitPushResult
from capabilities.developer.git_push_changes.service import GitPushService


class GitPushChangesCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[GitPushConfig] = None,
        memory_service: Any = None,
    ):
        self.service = GitPushService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> GitPushResult:
        return await self.service.execute_git_push(inputs)

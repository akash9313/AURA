from typing import Any, Dict, Optional

from capabilities.developer.git_commit_changes.configuration import GitCommitConfig
from capabilities.developer.git_commit_changes.models import GitCommitResult
from capabilities.developer.git_commit_changes.service import GitCommitService


class GitCommitChangesCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[GitCommitConfig] = None,
        memory_service: Any = None,
    ):
        self.service = GitCommitService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> GitCommitResult:
        return await self.service.execute_git_commit(inputs)

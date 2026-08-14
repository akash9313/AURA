"""
GitPushChangesCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for git_push_changes.
"""

from typing import Any, Dict, Optional

from capabilities.developer.git_push_changes.configuration import GitPushConfig
from capabilities.developer.git_push_changes.models import GitPushResult
from capabilities.developer.git_push_changes.service import GitPushService


class GitPushChangesCapability:
    """
    Capability handler wrapping GitPushService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[GitPushConfig] = None,
        memory_service: Any = None,
    ):
        self.service = GitPushService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> GitPushResult:
        """
        Execute git_push_changes capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    repository_path, remote_name, branch_name,
                    set_upstream, require_confirmation.

        Returns:
            GitPushResult payload.
        """
        return await self.service.execute_git_push(inputs)

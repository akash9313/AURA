"""
GitCommitChangesCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for git_commit_changes.
"""

from typing import Any, Dict, Optional

from capabilities.developer.git_commit_changes.configuration import GitCommitConfig
from capabilities.developer.git_commit_changes.models import GitCommitResult
from capabilities.developer.git_commit_changes.service import GitCommitService


class GitCommitChangesCapability:
    """
    Capability handler wrapping GitCommitService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[GitCommitConfig] = None,
        memory_service: Any = None,
    ):
        self.service = GitCommitService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> GitCommitResult:
        """
        Execute git_commit_changes capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    repository_path, commit_message, files_to_include,
                    include_all_changes, allow_generated_message.

        Returns:
            GitCommitResult payload.
        """
        return await self.service.execute_git_commit(inputs)

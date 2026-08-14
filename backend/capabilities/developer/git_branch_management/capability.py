"""
GitBranchManagementCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for git_branch_management.
"""

from typing import Any, Dict, Optional

from capabilities.developer.git_branch_management.configuration import GitBranchConfig
from capabilities.developer.git_branch_management.models import BranchManagementResult
from capabilities.developer.git_branch_management.service import GitBranchManagementService


class GitBranchManagementCapability:
    """
    Capability handler wrapping GitBranchManagementService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[GitBranchConfig] = None,
        memory_service: Any = None,
    ):
        self.service = GitBranchManagementService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> BranchManagementResult:
        """
        Execute git_branch_management capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    repository_path, operation, branch_name, base_branch, force, confirm.

        Returns:
            BranchManagementResult payload.
        """
        return await self.service.execute_branch_management(inputs)

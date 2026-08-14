import asyncio
import logging
import os
import time
from typing import Any, Dict, Optional

from capabilities.developer.git_branch_management.branch_manager import BranchManager
from capabilities.developer.git_branch_management.configuration import GitBranchConfig
from capabilities.developer.git_branch_management.events import GitBranchEvent
from capabilities.developer.git_branch_management.models import BranchInputParams, BranchManagementResult
from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams

logger = logging.getLogger("AURA.Capabilities.GitBranch.Service")


class GitBranchManagementService:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[GitBranchConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or GitBranchConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.manager = BranchManager(conflict_detector=None)

    async def execute_branch_management(self, inputs: Dict[str, Any]) -> BranchManagementResult:
        start_time = time.time()
        params = BranchInputParams.from_dict(inputs)
        self._publish_event(GitBranchEvent.CAPABILITY_STARTED, {"inputs": inputs})

        if params.repository_path and os.path.exists(params.repository_path):
            repo_path = os.path.abspath(params.repository_path)
        else:
            open_params = OpenProjectInputParams(project_name=params.repository_path, absolute_path=params.repository_path)
            meta, candidates = self.locator.locate_project(open_params)
            repo_path = meta.root_path if meta else os.getcwd()
            repo_path = os.path.abspath(repo_path)

        if not os.path.isdir(repo_path):
            err_msg = f"Repository path '{repo_path}' does not exist!"
            self._publish_event(GitBranchEvent.CAPABILITY_FAILED, {"error": err_msg})
            return BranchManagementResult(
                repository_path=repo_path,
                operation=params.operation,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        self._publish_event(GitBranchEvent.REPOSITORY_RESOLVED, {"path": repo_path})

        result = self.manager.execute_operation(repo_path, params)
        result.execution_duration = time.time() - start_time

        if result.status == "completed":
            self._publish_event(GitBranchEvent.BRANCH_VERIFIED, result.to_dict())
            self._publish_event(GitBranchEvent.CAPABILITY_COMPLETED, result.to_dict())
        elif result.status == "blocked":
            self._publish_event(GitBranchEvent.BRANCH_OPERATION_BLOCKED, result.to_dict())
        else:
            self._publish_event(GitBranchEvent.CAPABILITY_FAILED, result.to_dict())

        if self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Git Branch Management: {params.operation} {params.branch_name or ''}",
                    goal=repo_path,
                    status=result.status,
                    capability_usage=["git_branch_management"],
                    verification_evidence=result.to_dict(),
                )
            except Exception:
                pass

        return result

    def _publish_event(self, event: GitBranchEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish git_branch_management event '{event.value}': {e}")

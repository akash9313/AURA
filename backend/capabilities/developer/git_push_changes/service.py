"""
git_push_changes Service Implementation.
Orchestrates Git repository validation, remote resolution, branch status analysis, safety policy evaluation,
async push execution, empirical verification, and Mission Memory recording.
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, Optional

from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams
from capabilities.developer.git_push_changes.branch_manager import BranchManager
from capabilities.developer.git_push_changes.configuration import GitPushConfig
from capabilities.developer.git_push_changes.events import GitPushEvent
from capabilities.developer.git_push_changes.models import GitPushInputParams, GitPushResult
from capabilities.developer.git_push_changes.push_executor import PushExecutor
from capabilities.developer.git_push_changes.push_policy import PushPolicy
from capabilities.developer.git_push_changes.remote_manager import MissingRemoteError, RemoteManager
from capabilities.developer.git_push_changes.repository import GitPushRepositoryProvider
from capabilities.developer.git_push_changes.verifier import PushVerifier

logger = logging.getLogger("AURA.Capabilities.GitPush.Service")


class GitPushService:
    """
    Service executing git_push_changes capability workflow.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[GitPushConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or GitPushConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.provider = GitPushRepositoryProvider()
        self.remote_manager = RemoteManager(provider=self.provider)
        self.branch_manager = BranchManager(provider=self.provider)
        self.policy = PushPolicy(config=self.config)
        self.executor = PushExecutor(provider=self.provider, config=self.config)
        self.verifier = PushVerifier(provider=self.provider)

    async def execute_git_push(self, inputs: Dict[str, Any]) -> GitPushResult:
        """
        Execute git_push_changes workflow.

        Args:
            inputs: Parameter dictionary.

        Returns:
            GitPushResult object.
        """
        start_time = time.time()
        params = GitPushInputParams.from_dict(inputs)
        logger.info(f"Starting git_push_changes for inputs: {inputs}...")
        self._publish_event(GitPushEvent.CAPABILITY_STARTED, {"inputs": inputs})

        # 1. Resolve & Validate Repository Directory
        if params.repository_path and os.path.exists(params.repository_path):
            root_path = os.path.abspath(params.repository_path)
        else:
            open_params = OpenProjectInputParams(project_name=params.repository_path, absolute_path=params.repository_path)
            meta, candidates = self.locator.locate_project(open_params)
            root_path = meta.root_path if meta else os.getcwd()
            root_path = os.path.abspath(root_path)

        if not self.provider.is_git_repository(root_path):
            err_msg = f"Directory '{root_path}' is not a valid Git repository!"
            logger.error(err_msg)
            self._publish_event(GitPushEvent.CAPABILITY_FAILED, {"error": err_msg})
            return GitPushResult(
                repository_path=root_path,
                status="failed",
                error_summary=err_msg,
                push_duration=time.time() - start_time,
            )

        self._publish_event(GitPushEvent.REPOSITORY_RESOLVED, {"path": root_path})

        # 2. Working Tree Cleanliness Check
        is_clean = self.provider.is_working_tree_clean(root_path)
        if not is_clean:
            err_msg = "Uncommitted changes exist in working tree. Please commit changes before pushing."
            logger.warning(err_msg)
            self._publish_event(GitPushEvent.CAPABILITY_COMPLETED, {"status": "uncommitted_changes", "message": err_msg})
            return GitPushResult(
                repository_path=root_path,
                remote_name=params.remote_name or "origin",
                branch=self.provider.get_current_branch(root_path),
                status="uncommitted_changes",
                error_summary=err_msg,
                push_duration=time.time() - start_time,
            )

        # 3. Resolve Remote & Branch
        try:
            remote_name, sanitized_url = self.remote_manager.resolve_remote(root_path, remote_name=params.remote_name or "origin")
            self._publish_event(GitPushEvent.REMOTE_RESOLVED, {"remote": remote_name, "url": sanitized_url})
        except MissingRemoteError as e:
            logger.error(str(e))
            self._publish_event(GitPushEvent.CAPABILITY_FAILED, {"error": str(e)})
            return GitPushResult(
                repository_path=root_path,
                status="failed",
                error_summary=str(e),
                push_duration=time.time() - start_time,
            )

        branch_status = self.branch_manager.analyze_branch_status(root_path, remote_name, requested_branch=params.branch_name)
        self._publish_event(GitPushEvent.BRANCH_RESOLVED, {"branch": branch_status.local_branch, "upstream": branch_status.upstream})
        self._publish_event(GitPushEvent.REMOTE_STATE_ANALYZED, {
            "ahead": branch_status.ahead_count,
            "behind": branch_status.behind_count,
            "local_head": branch_status.local_head,
            "remote_head": branch_status.remote_head,
        })

        # 4. Evaluate Safety Policy
        can_push, decision_status, policy_msg = self.policy.evaluate_push_policy(
            is_clean=is_clean,
            branch_status=branch_status,
            require_confirmation=params.require_confirmation,
        )

        if not can_push:
            if decision_status == "confirmation_required":
                self._publish_event(GitPushEvent.PUSH_CONFIRMATION_REQUIRED, {"reason": policy_msg})
            else:
                self._publish_event(GitPushEvent.CAPABILITY_COMPLETED, {"status": decision_status, "message": policy_msg})

            return GitPushResult(
                repository_path=root_path,
                remote_name=remote_name,
                branch=branch_status.local_branch,
                upstream=branch_status.upstream,
                commits_pushed=0,
                local_head=branch_status.local_head,
                remote_head=branch_status.remote_head,
                status=decision_status,
                error_summary=policy_msg,
                push_duration=time.time() - start_time,
            )

        # 5. Execute Async Push
        self._publish_event(GitPushEvent.PUSH_STARTED, {"remote": remote_name, "branch": branch_status.local_branch})
        ok_push, push_out, duration = await self.executor.execute_push_async(
            root_path=root_path,
            remote=remote_name,
            branch=branch_status.local_branch,
            set_upstream=params.set_upstream,
        )

        if not ok_push:
            err_summary = f"Git push command failed: {push_out}"
            logger.error(err_summary)
            self._publish_event(GitPushEvent.PUSH_FAILED, {"error": err_summary})
            return GitPushResult(
                repository_path=root_path,
                remote_name=remote_name,
                branch=branch_status.local_branch,
                upstream=branch_status.upstream,
                commits_pushed=0,
                local_head=branch_status.local_head,
                remote_head=branch_status.remote_head,
                status="failed",
                error_summary=err_summary,
                push_duration=duration,
            )

        # 6. Empirical Verification
        self._publish_event(GitPushEvent.REMOTE_STATE_VERIFICATION_STARTED, {"branch": branch_status.local_branch})
        is_verified, evidence = await self.verifier.verify_remote_push(
            root_path=root_path,
            remote=remote_name,
            branch=branch_status.local_branch,
            expected_head=branch_status.local_head,
        )
        self._publish_event(GitPushEvent.PUSH_VERIFIED, evidence)

        total_duration = time.time() - start_time

        result = GitPushResult(
            repository_path=root_path,
            remote_name=remote_name,
            branch=branch_status.local_branch,
            upstream=branch_status.upstream,
            commits_pushed=branch_status.ahead_count or 1,
            local_head=branch_status.local_head,
            remote_head=evidence.get("remote_head", branch_status.local_head),
            verification_status="verified" if is_verified else "failed",
            verification_evidence=evidence,
            push_duration=total_duration,
            status="completed" if is_verified else "failed",
        )

        # 7. Record Operational Memory
        if is_verified and self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Push branch {branch_status.local_branch} to {remote_name}",
                    goal=root_path,
                    status="completed",
                    capability_usage=["git_push_changes"],
                    verification_evidence=evidence,
                )
            except Exception as e:
                logger.warning(f"Failed to record git_push_changes experience in Mission Memory: {e}")

        self._publish_event(GitPushEvent.CAPABILITY_COMPLETED, result.to_dict())
        logger.info(f"Successfully pushed branch '{branch_status.local_branch}' to '{remote_name}' in {total_duration:.3f}s!")
        return result

    def _publish_event(self, event: GitPushEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish git_push_changes event '{event.value}': {e}")

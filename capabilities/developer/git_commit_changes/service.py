import asyncio
import logging
import os
import time
from typing import Any, Dict, Optional

from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams
from capabilities.developer.git_commit_changes.commit_executor import CommitExecutor, PathTraversalError
from capabilities.developer.git_commit_changes.configuration import GitCommitConfig
from capabilities.developer.git_commit_changes.diff_analyzer import DiffAnalyzer
from capabilities.developer.git_commit_changes.events import GitCommitEvent
from capabilities.developer.git_commit_changes.message_generator import CommitMessageGenerator
from capabilities.developer.git_commit_changes.models import GitCommitInputParams, GitCommitResult
from capabilities.developer.git_commit_changes.repository import GitRepositoryProvider
from capabilities.developer.git_commit_changes.status import GitStatusAnalyzer
from capabilities.developer.git_commit_changes.verifier import CommitVerifier

logger = logging.getLogger("AURA.Capabilities.GitCommit.Service")


class GitCommitService:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[GitCommitConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or GitCommitConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.provider = GitRepositoryProvider()
        self.status_analyzer = GitStatusAnalyzer()
        self.diff_analyzer = DiffAnalyzer(config=self.config)
        self.msg_generator = CommitMessageGenerator()
        self.executor = CommitExecutor(provider=self.provider)
        self.verifier = CommitVerifier(provider=self.provider)

    async def execute_git_commit(self, inputs: Dict[str, Any]) -> GitCommitResult:
        start_time = time.time()
        params = GitCommitInputParams.from_dict(inputs)
        self._publish_event(GitCommitEvent.CAPABILITY_STARTED, {"inputs": inputs})

        if params.repository_path and os.path.exists(params.repository_path):
            root_path = os.path.abspath(params.repository_path)
        else:
            open_params = OpenProjectInputParams(project_name=params.repository_path, absolute_path=params.repository_path)
            meta, candidates = self.locator.locate_project(open_params)
            root_path = meta.root_path if meta else os.getcwd()
            root_path = os.path.abspath(root_path)

        if not self.provider.is_git_repository(root_path):
            err_msg = f"Directory '{root_path}' is not a valid Git repository!"
            self._publish_event(GitCommitEvent.CAPABILITY_FAILED, {"error": err_msg})
            return GitCommitResult(
                repository_path=root_path,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        branch = self.provider.get_current_branch(root_path)
        self._publish_event(GitCommitEvent.REPOSITORY_RESOLVED, {"path": root_path, "branch": branch})

        raw_status = self.provider.get_status_porcelain(root_path)
        status_report = self.status_analyzer.analyze_status(raw_status, branch=branch)
        self._publish_event(GitCommitEvent.GIT_STATUS_ANALYZED, {
            "staged": status_report.staged_files,
            "unstaged": status_report.unstaged_files,
            "untracked": status_report.untracked_files,
        })

        if not status_report.has_changes:
            res_no_changes = GitCommitResult(
                repository_path=root_path,
                branch=branch,
                status="no_changes",
                execution_duration=time.time() - start_time,
            )
            self._publish_event(GitCommitEvent.CAPABILITY_COMPLETED, res_no_changes.to_dict())
            return res_no_changes

        diff_text = self.provider.get_diff(root_path)
        diff_summary, sensitive_files = self.diff_analyzer.analyze_diff_and_sensitive_files(status_report, diff_text)
        self._publish_event(GitCommitEvent.DIFF_ANALYZED, {"summary": diff_summary})

        if sensitive_files:
            self._publish_event(GitCommitEvent.SENSITIVE_FILE_DETECTED, {"sensitive_files": sensitive_files})
            self._publish_event(GitCommitEvent.COMMIT_CONFIRMATION_REQUIRED, {"reason": "Sensitive files detected", "files": sensitive_files})

            return GitCommitResult(
                repository_path=root_path,
                branch=branch,
                diff_summary=diff_summary,
                sensitive_files_detected=sensitive_files,
                status="confirmation_required",
                error="Commit paused due to sensitive files detection. Explicit confirmation required.",
                execution_duration=time.time() - start_time,
            )

        commit_msg = self.msg_generator.generate_message(params.commit_message, status_report)

        self._publish_event(GitCommitEvent.COMMIT_STARTED, {"message": commit_msg})
        try:
            ok_commit, commit_hash, committed_files, excluded_files = self.executor.stage_and_commit(
                root_path=root_path,
                status_report=status_report,
                message=commit_msg,
                files_to_include=params.files_to_include,
                include_all=params.include_all_changes,
            )
        except (PathTraversalError, Exception) as e:
            err_msg = f"Commit execution failed: {e}"
            self._publish_event(GitCommitEvent.CAPABILITY_FAILED, {"error": err_msg})
            return GitCommitResult(
                repository_path=root_path,
                branch=branch,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        if not ok_commit or not commit_hash:
            err_msg = "Git commit command failed."
            self._publish_event(GitCommitEvent.CAPABILITY_FAILED, {"error": err_msg})
            return GitCommitResult(
                repository_path=root_path,
                branch=branch,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        self._publish_event(GitCommitEvent.FILES_STAGED, {"files": committed_files})
        self._publish_event(GitCommitEvent.COMMIT_CREATED, {"hash": commit_hash, "message": commit_msg})

        self._publish_event(GitCommitEvent.COMMIT_VERIFICATION_STARTED, {"hash": commit_hash})
        is_verified, evidence = await self.verifier.verify_commit(
            root_path=root_path,
            expected_hash=commit_hash,
            expected_message=commit_msg,
            files_committed=committed_files,
        )
        self._publish_event(GitCommitEvent.COMMIT_VERIFIED, evidence)

        total_duration = time.time() - start_time

        result = GitCommitResult(
            repository_path=root_path,
            branch=branch,
            commit_hash=commit_hash,
            commit_message=commit_msg,
            files_committed=committed_files,
            files_excluded=excluded_files,
            diff_summary=diff_summary,
            sensitive_files_detected=sensitive_files,
            verification_status="verified" if is_verified else "failed",
            verification_evidence=evidence,
            execution_duration=total_duration,
            status="completed" if is_verified else "failed",
        )

        if is_verified and self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Commit changes in {os.path.basename(root_path)}",
                    goal=root_path,
                    status="completed",
                    capability_usage=["git_commit_changes"],
                    verification_evidence=evidence,
                )
            except Exception:
                pass

        self._publish_event(GitCommitEvent.CAPABILITY_COMPLETED, result.to_dict())
        return result

    def _publish_event(self, event: GitCommitEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish git_commit_changes event '{event.value}': {e}")

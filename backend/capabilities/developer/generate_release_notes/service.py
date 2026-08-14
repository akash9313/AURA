"""
generate_release_notes Service Implementation.
Orchestrates commit range resolution, git history fetching, change classification,
release note generation, security verification, safe file writing, and Mission Memory recording.
Strictly READ-ONLY with respect to project source code and Git configuration!
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, Optional

from capabilities.developer.generate_release_notes.change_classifier import ChangeClassifier
from capabilities.developer.generate_release_notes.configuration import ReleaseNotesConfig
from capabilities.developer.generate_release_notes.events import ReleaseNotesEvent
from capabilities.developer.generate_release_notes.git_history import GitHistoryFetcher
from capabilities.developer.generate_release_notes.models import ReleaseNotesInputParams, ReleaseNotesResult
from capabilities.developer.generate_release_notes.notes_generator import NotesGenerator
from capabilities.developer.generate_release_notes.verifier import ReleaseNotesVerifier
from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams

logger = logging.getLogger("AURA.Capabilities.ReleaseNotes.Service")


class GenerateReleaseNotesService:
    """
    Service executing generate_release_notes capability workflow.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[ReleaseNotesConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or ReleaseNotesConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.history_fetcher = GitHistoryFetcher()
        self.classifier = ChangeClassifier()
        self.notes_generator = NotesGenerator()
        self.verifier = ReleaseNotesVerifier()

    async def execute_generate_notes(self, inputs: Dict[str, Any]) -> ReleaseNotesResult:
        """
        Execute generate_release_notes workflow.

        Args:
            inputs: Parameter dictionary.

        Returns:
            ReleaseNotesResult payload.
        """
        start_time = time.time()
        params = ReleaseNotesInputParams.from_dict(inputs)
        logger.info(f"Starting generate_release_notes for inputs: {inputs}...")
        self._publish_event(ReleaseNotesEvent.CAPABILITY_STARTED, {"inputs": inputs})

        # 1. Resolve Repository Path
        if params.repository_path and os.path.exists(params.repository_path):
            repo_path = os.path.abspath(params.repository_path)
        else:
            open_params = OpenProjectInputParams(project_name=params.repository_path, absolute_path=params.repository_path)
            meta, candidates = self.locator.locate_project(open_params)
            repo_path = meta.root_path if meta else os.getcwd()
            repo_path = os.path.abspath(repo_path)

        if not os.path.isdir(repo_path):
            err_msg = f"Repository path '{repo_path}' does not exist!"
            logger.error(err_msg)
            self._publish_event(ReleaseNotesEvent.CAPABILITY_FAILED, {"error": err_msg})
            return ReleaseNotesResult(
                repository_path=repo_path,
                release_version=params.release_version,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        # 2. Resolve Release Range
        f_ref, t_ref, range_str = self.history_fetcher.resolve_range(
            repo_path=repo_path,
            from_ref=params.from_ref,
            to_ref=params.to_ref,
            tag=params.tag,
            commit_range=params.commit_range,
        )
        self._publish_event(ReleaseNotesEvent.RELEASE_RANGE_RESOLVED, {"from": f_ref, "to": t_ref, "range": range_str})

        # 3. Fetch Git History & Diff Files
        commits = self.history_fetcher.fetch_commits(repo_path, range_str)
        files_changed = self.history_fetcher.fetch_changed_files(repo_path, range_str)
        self._publish_event(ReleaseNotesEvent.GIT_HISTORY_ANALYZED, {"commits": len(commits), "files": len(files_changed)})

        # 4. Classify Changes
        categories = self.classifier.classify_changes(commits, files_changed)
        self._publish_event(ReleaseNotesEvent.CHANGES_CLASSIFIED, {"features": len(categories["features"]), "fixes": len(categories["bug_fixes"])})

        if categories["breaking_changes"]:
            self._publish_event(ReleaseNotesEvent.BREAKING_CHANGES_ANALYZED, {"count": len(categories["breaking_changes"])})
        if categories["security_changes"]:
            self._publish_event(ReleaseNotesEvent.SECURITY_CHANGES_ANALYZED, {"count": len(categories["security_changes"])})

        result = ReleaseNotesResult(
            repository_path=repo_path,
            from_ref=f_ref,
            to_ref=t_ref,
            release_version=params.release_version,
            commit_count=len(commits),
            files_changed=files_changed,
            features=categories["features"],
            bug_fixes=categories["bug_fixes"],
            improvements=categories["improvements"],
            performance_changes=categories["performance_changes"],
            security_changes=categories["security_changes"],
            breaking_changes=categories["breaking_changes"],
            dependency_changes=categories["dependency_changes"],
            documentation_changes=categories["documentation_changes"],
            status="completed",
        )

        # 5. Generate Release Notes
        self._publish_event(ReleaseNotesEvent.RELEASE_NOTES_GENERATION_STARTED, {"format": params.output_format})
        result.generated_notes = self.notes_generator.generate_notes(result, fmt=params.output_format)
        self._publish_event(ReleaseNotesEvent.RELEASE_NOTES_GENERATED, {"size": len(result.generated_notes)})

        # 6. Verify Release Notes
        self._publish_event(ReleaseNotesEvent.RELEASE_NOTES_VERIFICATION_STARTED, {})
        v_ok, v_reason = self.verifier.verify_release_notes(result.to_dict(), result.generated_notes)
        result.verification_status = "VERIFIED" if v_ok else "FAILED"
        self._publish_event(ReleaseNotesEvent.RELEASE_NOTES_VERIFIED, {"verified": v_ok, "reason": v_reason})

        # 7. Write Output File if Requested in "generate" or "update_changelog" User Mode
        if params.user_mode in ("generate", "update_changelog") and params.output_path:
            out_p = os.path.abspath(os.path.join(repo_path, params.output_path))
            os.makedirs(os.path.dirname(out_p), exist_ok=True)
            with open(out_p, "w", encoding="utf-8") as f:
                f.write(result.generated_notes)
            result.output_path = out_p
            self._publish_event(ReleaseNotesEvent.RELEASE_NOTES_WRITTEN, {"file": out_p})

        result.execution_duration = time.time() - start_time

        # 8. Record Operational Memory
        if self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Generate Release Notes: {params.release_version} ({range_str})",
                    goal=repo_path,
                    status=result.status,
                    capability_usage=["generate_release_notes"],
                    verification_evidence=result.to_dict(),
                )
            except Exception as e:
                logger.warning(f"Failed to record generate_release_notes in Mission Memory: {e}")

        self._publish_event(ReleaseNotesEvent.CAPABILITY_COMPLETED, result.to_dict())
        logger.info(f"Finished generate_release_notes for version '{params.release_version}': {len(commits)} commits, status='{result.status}' in {result.execution_duration:.3f}s")
        return result

    def _publish_event(self, event: ReleaseNotesEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish generate_release_notes event '{event.value}': {e}")

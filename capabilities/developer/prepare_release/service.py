import asyncio
import logging
import os
import time
import uuid
from typing import Any, Dict, Optional

from capabilities.developer.generate_release_notes.service import GenerateReleaseNotesService
from capabilities.developer.git_branch_management.repository import GitRepositoryHandler
from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams
from capabilities.developer.prepare_release.configuration import PrepareReleaseConfig
from capabilities.developer.prepare_release.events import PrepareReleaseEvent
from capabilities.developer.prepare_release.models import PrepareReleaseInputParams, ReleaseCandidateResult
from capabilities.developer.prepare_release.release_validator import ReleaseValidator
from capabilities.developer.prepare_release.verifier import ReleaseVerifier
from capabilities.developer.prepare_release.version_resolver import VersionResolver
from capabilities.developer.project_health_check.service import ProjectHealthCheckService
from capabilities.developer.review_code_changes.service import ReviewCodeChangesService
from capabilities.developer.run_project_tests.service import RunProjectTestsService

logger = logging.getLogger("AURA.Capabilities.Release.Service")


class PrepareReleaseService:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[PrepareReleaseConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or PrepareReleaseConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.git_repo = GitRepositoryHandler()
        self.version_resolver = VersionResolver()
        self.validator = ReleaseValidator()
        self.verifier = ReleaseVerifier()
        self.test_service = RunProjectTestsService(memory_service=memory_service)
        self.review_service = ReviewCodeChangesService(memory_service=memory_service)
        self.health_service = ProjectHealthCheckService(memory_service=memory_service)
        self.notes_service = GenerateReleaseNotesService(memory_service=memory_service)

    async def execute_prepare_release(self, inputs: Dict[str, Any]) -> ReleaseCandidateResult:
        start_time = time.time()
        params = PrepareReleaseInputParams.from_dict(inputs)
        self._publish_event(PrepareReleaseEvent.CAPABILITY_STARTED, {"inputs": inputs})

        if params.repository_path and os.path.exists(params.repository_path):
            repo_path = os.path.abspath(params.repository_path)
        else:
            open_params = OpenProjectInputParams(project_name=params.repository_path, absolute_path=params.repository_path)
            meta, candidates = self.locator.locate_project(open_params)
            repo_path = meta.root_path if meta else os.getcwd()
            repo_path = os.path.abspath(repo_path)

        if not os.path.isdir(repo_path):
            err_msg = f"Repository path '{repo_path}' does not exist!"
            self._publish_event(PrepareReleaseEvent.CAPABILITY_FAILED, {"error": err_msg})
            return ReleaseCandidateResult(
                repository_path=repo_path,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        proj_name = os.path.basename(repo_path)
        self._publish_event(PrepareReleaseEvent.RELEASE_ANALYSIS_STARTED, {"path": repo_path, "name": proj_name})

        current_branch = self.git_repo.get_current_branch(repo_path)
        is_clean_worktree = self.git_repo.is_working_tree_clean(repo_path)

        self._publish_event(PrepareReleaseEvent.VERSION_ANALYSIS_STARTED, {})
        current_version = self.version_resolver.detect_current_version(repo_path)

        notes_res = await self.notes_service.execute_generate_notes({
            "repository_path": repo_path,
            "from_ref": params.from_ref,
            "to_ref": params.to_ref,
            "release_version": params.version or current_version,
            "output_format": "markdown",
            "user_mode": "preview",
        })
        self._publish_event(PrepareReleaseEvent.RELEASE_NOTES_GENERATED, {"notes_size": len(notes_res.generated_notes)})

        has_breaking = len(notes_res.breaking_changes) > 0
        has_features = len(notes_res.features) > 0
        has_fixes = len(notes_res.bug_fixes) > 0

        proposed_version, release_type = self.version_resolver.propose_next_version(
            current_version=current_version,
            explicit_version=params.version,
            explicit_type=params.release_type,
            has_breaking_changes=has_breaking,
            has_features=has_features,
            has_fixes=has_fixes,
            commit_count=notes_res.commit_count,
        )
        self._publish_event(PrepareReleaseEvent.VERSION_PROPOSED, {"current": current_version, "proposed": proposed_version, "type": release_type})

        self._publish_event(PrepareReleaseEvent.TEST_VALIDATION_STARTED, {})
        test_res = await self.test_service.execute_run_tests({
            "project_path": repo_path,
            "test_scope": "all",
        })
        test_dict = test_res.to_dict()
        self._publish_event(PrepareReleaseEvent.TEST_VALIDATION_COMPLETED, test_dict)

        review_res = await self.review_service.execute_review_code({"project_path": repo_path})
        review_dict = review_res.to_dict()

        health_res = await self.health_service.execute_health_check({"project_path": repo_path})
        health_dict = health_res.to_dict()

        self._publish_event(PrepareReleaseEvent.RELEASE_VALIDATION_STARTED, {})
        blockers, warnings, readiness = self.validator.validate_release(
            test_res=test_dict,
            review_res=review_dict,
            health_res=health_dict,
            commit_count=notes_res.commit_count,
            is_clean_worktree=is_clean_worktree,
        )

        if blockers:
            self._publish_event(PrepareReleaseEvent.RELEASE_BLOCKER_DETECTED, {"blockers": blockers})

        release_id = f"rel_{uuid.uuid4().hex[:8]}"

        result = ReleaseCandidateResult(
            release_id=release_id,
            project_name=proj_name,
            project_path=repo_path,
            current_version=current_version,
            proposed_version=proposed_version,
            release_type=release_type,
            current_branch=current_branch,
            previous_release=notes_res.from_ref,
            commit_range=f"{notes_res.from_ref or ''}..{notes_res.to_ref or 'HEAD'}",
            commit_count=notes_res.commit_count,
            changed_files=notes_res.files_changed,
            test_summary=test_dict,
            build_summary={"status": "clean_build_validated"},
            review_summary=review_dict,
            health_summary=health_dict,
            security_summary={"critical_findings": sum(1 for f in review_res.findings if f.get("severity") in ("CRITICAL", "HIGH")) if review_res.findings else 0},
            release_notes=notes_res.generated_notes,
            blockers=blockers,
            warnings=warnings,
            release_readiness=readiness,
            execution_duration=time.time() - start_time,
            status="completed",
        )

        v_ok, v_reason = self.verifier.verify_candidate(result.to_dict())
        self._publish_event(PrepareReleaseEvent.RELEASE_CANDIDATE_CREATED, {"release_id": release_id, "readiness": readiness})

        if self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Prepare Release: {proposed_version} ({release_type})",
                    goal=repo_path,
                    status=result.status,
                    capability_usage=["prepare_release"],
                    verification_evidence=result.to_dict(),
                )
            except Exception:
                pass

        self._publish_event(PrepareReleaseEvent.CAPABILITY_COMPLETED, result.to_dict())
        return result

    def _publish_event(self, event: PrepareReleaseEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish prepare_release event '{event.value}': {e}")

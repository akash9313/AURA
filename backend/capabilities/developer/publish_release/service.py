"""
publish_release Service Implementation.
Orchestrates candidate resolution, candidate validation, repository consistency check, provider authentication,
tag creation, release publishing, artifact uploading, post-publish verification, and Mission Memory recording.
"""

import asyncio
import logging
import os
import time
import uuid
from typing import Any, Dict, Optional

from capabilities.developer.git_branch_management.repository import GitRepositoryHandler
from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams
from capabilities.developer.prepare_release.service import PrepareReleaseService
from capabilities.developer.publish_release.configuration import PublishReleaseConfig
from capabilities.developer.publish_release.events import PublishReleaseEvent
from capabilities.developer.publish_release.github_provider import GitHubReleaseProvider
from capabilities.developer.publish_release.models import PublishReleaseInputParams, PublishReleaseResult
from capabilities.developer.publish_release.publisher import ReleasePublisher
from capabilities.developer.publish_release.release_validator import PublishReleaseValidator
from capabilities.developer.publish_release.verifier import PublishReleaseVerifier

logger = logging.getLogger("AURA.Capabilities.PublishRelease.Service")


class PublishReleaseService:
    """
    Service executing publish_release capability workflow.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[PublishReleaseConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or PublishReleaseConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.git_repo = GitRepositoryHandler()
        self.prepare_service = PrepareReleaseService(memory_service=memory_service)
        self.validator = PublishReleaseValidator(repo_handler=self.git_repo)
        self.publisher = ReleasePublisher(git_repo=self.git_repo)
        self.verifier = PublishReleaseVerifier()
        self.github_provider = GitHubReleaseProvider()

    async def execute_publish_release(self, inputs: Dict[str, Any]) -> PublishReleaseResult:
        """
        Execute publish_release workflow.

        Args:
            inputs: Parameter dictionary.

        Returns:
            PublishReleaseResult payload.
        """
        start_time = time.time()
        params = PublishReleaseInputParams.from_dict(inputs)
        logger.info(f"Starting publish_release for inputs: {inputs}...")
        self._publish_event(PublishReleaseEvent.CAPABILITY_STARTED, {"inputs": inputs})

        # 1. Resolve Repository Path
        if params.project_path and os.path.exists(params.project_path):
            repo_path = os.path.abspath(params.project_path)
        else:
            open_params = OpenProjectInputParams(project_name=params.project_path, absolute_path=params.project_path)
            meta, candidates = self.locator.locate_project(open_params)
            repo_path = meta.root_path if meta else os.getcwd()
            repo_path = os.path.abspath(repo_path)

        if not os.path.isdir(repo_path):
            err_msg = f"Repository path '{repo_path}' does not exist!"
            logger.error(err_msg)
            self._publish_event(PublishReleaseEvent.CAPABILITY_FAILED, {"error": err_msg})
            return PublishReleaseResult(
                repository=repo_path,
                provider=params.provider,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        proj_name = os.path.basename(repo_path)

        # 2. Resolve Release Candidate
        cand_dict = params.release_candidate
        if not cand_dict:
            prep_res = await self.prepare_service.execute_prepare_release({
                "repository_path": repo_path,
                "version": params.version,
                "release_type": params.release_type,
            })
            cand_dict = prep_res.to_dict()

        self._publish_event(PublishReleaseEvent.RELEASE_CANDIDATE_RESOLVED, {"release_id": cand_dict.get("release_id")})

        # Determine Version & Tag Name
        version = params.version or cand_dict.get("proposed_version") or "1.0.0"
        version_clean = version.lstrip("v")
        tag_name = params.tag_name or f"{self.config.tag_prefix}{version_clean}"
        release_title = params.release_title or f"Release {tag_name}"
        release_notes = params.release_notes or cand_dict.get("release_notes") or f"# Release {tag_name}"
        commit_hash = cand_dict.get("commit_hash") or self.git_repo.get_head_commit(repo_path)

        # 3. Candidate & State Validation
        self._publish_event(PublishReleaseEvent.RELEASE_VALIDATION_STARTED, {})
        val_ok, val_msg = self.validator.validate_candidate_and_state(repo_path, cand_dict, tag_name)

        if not val_ok:
            self._publish_event(PublishReleaseEvent.RELEASE_BLOCKED, {"reason": val_msg})
            return PublishReleaseResult(
                release_id=cand_dict.get("release_id", f"rel_{uuid.uuid4().hex[:8]}"),
                project_name=proj_name,
                repository=repo_path,
                version=version_clean,
                release_type=cand_dict.get("release_type", "PATCH"),
                commit_hash=commit_hash,
                tag_name=tag_name,
                provider=params.provider,
                release_status="BLOCKED",
                verification_status="FAILED",
                status="blocked",
                error=val_msg,
                execution_duration=time.time() - start_time,
            )

        self._publish_event(PublishReleaseEvent.RELEASE_VALIDATED, {"tag": tag_name})

        # 4. Check Provider Auth
        auth_ok, auth_msg = self.github_provider.validate_auth(repo_path)

        # 5. User Confirmation Event
        if params.confirm:
            self._publish_event(PublishReleaseEvent.RELEASE_CONFIRMATION_REQUIRED, {
                "project": proj_name,
                "version": version_clean,
                "commit": commit_hash[:7] if commit_hash else "",
                "provider": params.provider,
            })

        # 6. Execute Release Creation & Artifact Upload
        self._publish_event(PublishReleaseEvent.RELEASE_PUBLISH_STARTED, {"provider": params.provider, "tag": tag_name})
        pub_ok, remote_id, rel_url, uploaded_arts, pub_msg = self.publisher.publish(
            repo_path=repo_path,
            provider_name=params.provider,
            tag_name=tag_name,
            title=release_title,
            notes=release_notes,
            artifacts=params.artifacts,
            draft=params.draft,
            prerelease=params.prerelease,
        )

        if not pub_ok:
            self._publish_event(PublishReleaseEvent.CAPABILITY_FAILED, {"error": pub_msg})
            return PublishReleaseResult(
                release_id=cand_dict.get("release_id", f"rel_{uuid.uuid4().hex[:8]}"),
                project_name=proj_name,
                repository=repo_path,
                version=version_clean,
                commit_hash=commit_hash,
                tag_name=tag_name,
                provider=params.provider,
                release_status="FAILED",
                status="failed",
                error=pub_msg,
                execution_duration=time.time() - start_time,
            )

        self._publish_event(PublishReleaseEvent.RELEASE_PUBLISHED, {"url": rel_url, "id": remote_id})

        # 7. Post-Publish Verification
        self._publish_event(PublishReleaseEvent.RELEASE_VERIFICATION_STARTED, {})
        v_ok, v_reason = self.verifier.verify_publication(rel_url, tag_name)

        if v_ok:
            self._publish_event(PublishReleaseEvent.RELEASE_VERIFIED, {"url": rel_url})
        else:
            self._publish_event(PublishReleaseEvent.RELEASE_VERIFICATION_FAILED, {"reason": v_reason})

        total_duration = time.time() - start_time

        result = PublishReleaseResult(
            release_id=cand_dict.get("release_id", f"rel_{uuid.uuid4().hex[:8]}"),
            project_name=proj_name,
            repository=repo_path,
            version=version_clean,
            release_type=cand_dict.get("release_type", "PATCH"),
            commit_hash=commit_hash,
            tag_name=tag_name,
            provider=params.provider,
            release_id_remote=remote_id,
            release_url=rel_url,
            artifacts_uploaded=uploaded_arts,
            release_status="DRAFT" if params.draft else "PUBLISHED",
            verification_status="VERIFIED" if v_ok else "FAILED",
            verification_evidence={"remote_id": remote_id, "url": rel_url, "summary": v_reason},
            execution_duration=total_duration,
            status="completed" if v_ok else "failed",
        )

        # 8. Record Operational Memory
        if v_ok and self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Publish Release: {tag_name} ({params.provider})",
                    goal=repo_path,
                    status=result.status,
                    capability_usage=["publish_release"],
                    verification_evidence=result.to_dict(),
                )
            except Exception as e:
                logger.warning(f"Failed to record publish_release in Mission Memory: {e}")

        self._publish_event(PublishReleaseEvent.CAPABILITY_COMPLETED, result.to_dict())
        logger.info(f"Finished publish_release for '{proj_name}' ({tag_name}): url='{rel_url}' in {total_duration:.3f}s")
        return result

    def _publish_event(self, event: PublishReleaseEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish publish_release event '{event.value}': {e}")

"""
open_existing_project Service Implementation.
Orchestrates project location, detection, editor selection, non-destructive launching, empirical verification, and Mission Memory recording.
"""

import asyncio
import logging
import time
from typing import Any, Dict, Optional

from capabilities.developer.open_existing_project.configuration import OpenProjectConfig
from capabilities.developer.open_existing_project.editor_launcher import EditorLauncher
from capabilities.developer.open_existing_project.events import OpenProjectEvent
from capabilities.developer.open_existing_project.locator import ProjectLocator, ProjectNotFoundError
from capabilities.developer.open_existing_project.models import (
    OpenProjectInputParams,
    OpenProjectResult,
    ProjectMetadata,
)
from capabilities.developer.open_existing_project.project_detector import ProjectDetector
from capabilities.developer.open_existing_project.verifier import ProjectVerifier

logger = logging.getLogger("AURA.Capabilities.OpenProject.Service")


class OpenExistingProjectService:
    """
    Service executing open_existing_project capability workflow.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[OpenProjectConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or OpenProjectConfig()
        self.memory_service = memory_service
        self.detector = ProjectDetector()
        self.locator = ProjectLocator(config=self.config, memory_service=memory_service)
        self.editor_launcher = EditorLauncher(config=self.config)
        self.verifier = ProjectVerifier()

    async def execute_open_project(self, inputs: Dict[str, Any]) -> OpenProjectResult:
        """
        Execute open_existing_project workflow.

        Args:
            inputs: Input parameters dictionary.

        Returns:
            OpenProjectResult payload.
        """
        start_time = time.time()
        params = OpenProjectInputParams.from_dict(inputs)
        logger.info(f"Starting open_existing_project workflow for inputs: {inputs}...")
        self._publish_event(OpenProjectEvent.CAPABILITY_STARTED, {"inputs": inputs})

        recovery_attempts = 0

        # 1. Project Search & Location
        self._publish_event(OpenProjectEvent.PROJECT_SEARCH_STARTED, {"query": params.project_name or params.absolute_path})
        try:
            meta, candidates = self.locator.locate_project(params)
        except ProjectNotFoundError as e:
            logger.error(f"Project location failed: {e}")
            self._publish_event(OpenProjectEvent.CAPABILITY_FAILED, {"error": str(e)})
            return OpenProjectResult(
                status="failed",
                error=str(e),
                execution_duration=time.time() - start_time,
            )

        # Handle Ambiguous Candidates
        if candidates and not meta:
            logger.info(f"Ambiguous query '{params.project_name}' returned {len(candidates)} candidates.")
            self._publish_event(OpenProjectEvent.CAPABILITY_COMPLETED, {
                "status": "ambiguous",
                "candidate_count": len(candidates),
            })
            return OpenProjectResult(
                status="ambiguous",
                candidates=candidates,
                execution_duration=time.time() - start_time,
            )

        self._publish_event(OpenProjectEvent.PROJECT_FOUND, meta.to_dict())

        # 2. Select & Launch Editor
        self._publish_event(OpenProjectEvent.EDITOR_LAUNCH_STARTED, {"project": meta.project_name, "editor": params.preferred_editor})
        try:
            editor_name, editor_pid = self.editor_launcher.select_and_launch(meta, preferred_editor=params.preferred_editor)
        except Exception as e:
            logger.warning(f"Primary editor launch exception ({e}). Applying recovery strategy...")
            recovery_attempts += 1
            # Fallback retry launcher
            try:
                editor_name, editor_pid = self.editor_launcher.select_and_launch(meta, preferred_editor="explorer.exe")
            except Exception as ex:
                self._publish_event(OpenProjectEvent.CAPABILITY_FAILED, {"error": str(ex)})
                return OpenProjectResult(
                    project_name=meta.project_name,
                    project_path=meta.root_path,
                    project_type=meta.project_type,
                    status="failed",
                    error=str(ex),
                    execution_duration=time.time() - start_time,
                    recovery_attempts=recovery_attempts,
                )

        self._publish_event(OpenProjectEvent.EDITOR_READY, {"editor": editor_name, "pid": editor_pid})

        # 3. Empirical Verification
        self._publish_event(OpenProjectEvent.PROJECT_VERIFICATION_STARTED, {"project": meta.project_name})
        evidence = await self.verifier.verify_project_open(meta, editor_name, editor_pid)
        self._publish_event(OpenProjectEvent.PROJECT_VERIFIED, evidence)

        total_duration = time.time() - start_time

        result = OpenProjectResult(
            project_name=meta.project_name,
            project_path=meta.root_path,
            project_type=meta.project_type,
            editor=editor_name,
            editor_process_id=editor_pid,
            git_repository=meta.git_repository,
            verification_status=evidence.get("verification_status", "verified"),
            verification_evidence=evidence,
            execution_duration=total_duration,
            recovery_attempts=recovery_attempts,
            status="completed",
        )

        # 4. Record Operational Experience in Mission Memory
        if self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Open project {meta.project_name}",
                    goal=meta.root_path,
                    status="completed",
                    capability_usage=["open_existing_project"],
                    verification_evidence=evidence,
                )
            except Exception as e:
                logger.warning(f"Failed to record operational experience in Mission Memory: {e}")

        self._publish_event(OpenProjectEvent.CAPABILITY_COMPLETED, result.to_dict())
        logger.info(f"Successfully opened project '{meta.project_name}' in editor '{editor_name}' in {total_duration:.3f}s!")
        return result

    def _publish_event(self, event: OpenProjectEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish open_existing_project event '{event.value}': {e}")

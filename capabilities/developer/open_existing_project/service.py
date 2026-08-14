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
        start_time = time.time()
        params = OpenProjectInputParams.from_dict(inputs)
        self._publish_event(OpenProjectEvent.CAPABILITY_STARTED, {"inputs": inputs})

        recovery_attempts = 0

        self._publish_event(OpenProjectEvent.PROJECT_SEARCH_STARTED, {"query": params.project_name or params.absolute_path})
        try:
            meta, candidates = self.locator.locate_project(params)
        except ProjectNotFoundError as e:
            self._publish_event(OpenProjectEvent.CAPABILITY_FAILED, {"error": str(e)})
            return OpenProjectResult(
                status="failed",
                error=str(e),
                execution_duration=time.time() - start_time,
            )

        if candidates and not meta:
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

        self._publish_event(OpenProjectEvent.EDITOR_LAUNCH_STARTED, {"project": meta.project_name, "editor": params.preferred_editor})
        try:
            editor_name, editor_pid = self.editor_launcher.select_and_launch(meta, preferred_editor=params.preferred_editor)
        except Exception as e:
            recovery_attempts += 1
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

        if self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Open project {meta.project_name}",
                    goal=meta.root_path,
                    status="completed",
                    capability_usage=["open_existing_project"],
                    verification_evidence=evidence,
                )
            except Exception:
                pass

        self._publish_event(OpenProjectEvent.CAPABILITY_COMPLETED, result.to_dict())
        return result

    def _publish_event(self, event: OpenProjectEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish open_existing_project event '{event.value}': {e}")

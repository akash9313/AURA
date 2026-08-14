"""
run_project Service Implementation.
Orchestrates project command resolution, non-blocking process management, output monitoring, port detection, readiness verification, recovery strategies, and Mission Memory recording.
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, Optional

from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams
from capabilities.developer.run_project.command_resolver import CommandResolver, UnsafeCommandError
from capabilities.developer.run_project.configuration import RunProjectConfig
from capabilities.developer.run_project.events import RunProjectEvent
from capabilities.developer.run_project.models import (
    ProcessState,
    RunProjectInputParams,
    RunProjectResult,
)
from capabilities.developer.run_project.port_detector import PortDetector
from capabilities.developer.run_project.process_manager import ManagedProcess, ProcessManager
from capabilities.developer.run_project.verifier import RunProjectVerifier

logger = logging.getLogger("AURA.Capabilities.RunProject.Service")


class ProjectRunnerService:
    """
    Service executing run_project capability workflow.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[RunProjectConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or RunProjectConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.resolver = CommandResolver(config=self.config)
        self.process_manager = ProcessManager()
        self.port_detector = PortDetector()
        self.verifier = RunProjectVerifier(port_detector=self.port_detector)

    async def execute_run_project(self, inputs: Dict[str, Any]) -> RunProjectResult:
        """
        Execute run_project capability workflow.

        Args:
            inputs: Parameter dictionary.

        Returns:
            RunProjectResult object.
        """
        start_time = time.time()
        params = RunProjectInputParams.from_dict(inputs)
        logger.info(f"Starting run_project capability execution for inputs: {inputs}...")
        self._publish_event(RunProjectEvent.CAPABILITY_STARTED, {"inputs": inputs})

        recovery_attempts = 0

        # 1. Project Directory Resolution
        self._publish_event(RunProjectEvent.PROJECT_ANALYSIS_STARTED, {"inputs": inputs})
        try:
            open_params = OpenProjectInputParams(
                project_name=params.project_name,
                absolute_path=params.project_path,
            )
            meta, candidates = self.locator.locate_project(open_params)
            if not meta and candidates:
                # Disambiguate by taking first candidate for execution pipeline if multiple exist
                meta = self.locator.detector.detect_project(candidates[0].path)
        except Exception as e:
            err_msg = f"Failed to resolve project directory: {e}"
            logger.error(err_msg)
            self._publish_event(RunProjectEvent.CAPABILITY_FAILED, {"error": err_msg})
            return RunProjectResult(
                status=ProcessState.FAILED.value,
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        root_path = meta.root_path
        self._publish_event(RunProjectEvent.PROJECT_ANALYZED, meta.to_dict())

        # 2. Command Resolution
        try:
            cmd, project_type, pkg_mgr, target_port = self.resolver.resolve_command(
                project_path=root_path,
                preferred_pkg_mgr=params.preferred_package_manager,
                preferred_mode=params.preferred_run_mode,
                preferred_port=params.preferred_port,
            )
        except (UnsafeCommandError, Exception) as e:
            err_msg = f"Command resolution failed: {e}"
            logger.error(err_msg)
            self._publish_event(RunProjectEvent.CAPABILITY_FAILED, {"error": err_msg})
            return RunProjectResult(
                project_name=meta.project_name,
                project_path=root_path,
                project_type=meta.project_type,
                status=ProcessState.FAILED.value,
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        self._publish_event(RunProjectEvent.RUN_COMMAND_RESOLVED, {"command": cmd, "port": target_port})

        # 3. Port Conflict Recovery
        if target_port and self.port_detector.is_port_listening(target_port):
            logger.warning(f"Port {target_port} occupied. Attempting port recovery...")
            recovery_attempts += 1
            alt_port = self.port_detector.find_available_port(target_port + 1)
            target_port = alt_port

        # 4. Asynchronous Non-Blocking Process Execution
        managed_proc: Optional[ManagedProcess] = None
        for attempt in range(self.config.max_retries):
            try:
                managed_proc = await self.process_manager.start_process(cmd, cwd=root_path)
                self._publish_event(RunProjectEvent.PROCESS_STARTED, {"pid": managed_proc.pid, "command": cmd})
                break
            except Exception as e:
                recovery_attempts += 1
                logger.warning(f"Attempt {attempt + 1} to launch process failed: {e}")
                await asyncio.sleep(0.1)

        if not managed_proc:
            err_msg = "Failed to launch project process after retries."
            self._publish_event(RunProjectEvent.PROJECT_STARTUP_FAILED, {"error": err_msg})
            return RunProjectResult(
                project_name=meta.project_name,
                project_path=root_path,
                project_type=project_type,
                package_manager=pkg_mgr,
                command=cmd,
                status=ProcessState.FAILED.value,
                error=err_msg,
                execution_duration=time.time() - start_time,
                recovery_attempts=recovery_attempts,
            )

        # 5. Output Monitoring & Startup Readiness Verification
        startup_begin = time.time()
        is_verified, evidence = await self.verifier.verify_project_ready(
            project_name=meta.project_name,
            managed_process=managed_proc,
            port=target_port,
            max_wait_sec=self.config.readiness_timeout_sec,
        )

        startup_duration = time.time() - startup_begin
        final_state = await managed_proc.poll_state()

        if is_verified or final_state in (ProcessState.RUNNING, ProcessState.READY):
            final_status = ProcessState.READY.value
            self._publish_event(RunProjectEvent.PROJECT_READY, {"pid": managed_proc.pid, "port": target_port})
        else:
            final_status = final_state.value
            self._publish_event(RunProjectEvent.PROJECT_STARTUP_FAILED, {"pid": managed_proc.pid})

        final_url = f"http://localhost:{target_port}" if target_port else None
        stdout_summary, stderr_summary = "\n".join(managed_proc.monitor.stdout_lines[-10:]), "\n".join(managed_proc.monitor.stderr_lines[-10:])

        total_duration = time.time() - start_time

        result = RunProjectResult(
            project_name=meta.project_name,
            project_path=root_path,
            project_type=project_type,
            package_manager=pkg_mgr,
            command=cmd,
            process_id=managed_proc.pid,
            status=final_status,
            port=target_port,
            url=final_url,
            startup_duration=startup_duration,
            stdout_summary=stdout_summary,
            stderr_summary=stderr_summary,
            verification_status="verified" if is_verified else "failed",
            verification_evidence=evidence,
            recovery_attempts=recovery_attempts,
            exit_code=managed_proc.exit_code,
        )

        # 6. Record Operational Experience in Mission Memory
        if is_verified and self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Run project {meta.project_name}",
                    goal=root_path,
                    status="completed",
                    capability_usage=["run_project"],
                    verification_evidence=evidence,
                )
            except Exception as e:
                logger.warning(f"Failed to record run_project experience in Mission Memory: {e}")

        self._publish_event(RunProjectEvent.CAPABILITY_COMPLETED, result.to_dict())
        logger.info(f"Successfully completed run_project for '{meta.project_name}' (status: {final_status}, URL: {final_url}) in {total_duration:.3f}s!")
        return result

    def _publish_event(self, event: RunProjectEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish run_project event '{event.value}': {e}")

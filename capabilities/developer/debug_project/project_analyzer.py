import asyncio
import logging
import os
import time
from typing import Any, Optional, Tuple

from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams, ProjectMetadata
from capabilities.developer.run_project.command_resolver import CommandResolver
from capabilities.developer.run_project.process_manager import ProcessManager
from capabilities.developer.debug_project.configuration import DebugProjectConfig
from capabilities.developer.debug_project.error_parser import ErrorParser
from capabilities.developer.debug_project.models import DiagnosticReport

logger = logging.getLogger("AURA.Capabilities.DebugProject.ProjectAnalyzer")


class ProjectAnalyzer:
    def __init__(self, config: Optional[DebugProjectConfig] = None, memory_service: Any = None):
        self.config = config or DebugProjectConfig()
        self.locator = ProjectLocator(memory_service=memory_service)
        self.resolver = CommandResolver()
        self.parser = ErrorParser()

    async def analyze_and_reproduce(
        self,
        project_path: Optional[str] = None,
        project_name: Optional[str] = None,
    ) -> Tuple[ProjectMetadata, DiagnosticReport]:
        open_params = OpenProjectInputParams(project_name=project_name, absolute_path=project_path)
        meta, candidates = self.locator.locate_project(open_params)
        if not meta and candidates:
            meta = self.locator.detector.detect_project(candidates[0].path)

        root_path = meta.root_path

        cmd, p_type, pkg_mgr, port = self.resolver.resolve_command(root_path)

        process_manager = ProcessManager()
        managed_proc = await process_manager.start_process(cmd, cwd=root_path)

        await asyncio.sleep(self.config.reproduce_timeout_sec)
        await managed_proc.poll_state()

        stdout_text = "\n".join(managed_proc.monitor.stdout_lines)
        stderr_text = "\n".join(managed_proc.monitor.stderr_lines)

        await managed_proc.terminate()

        diagnostic = self.parser.parse_logs(stdout_text, stderr_text, command=cmd)
        return meta, diagnostic

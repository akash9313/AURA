import asyncio
import logging
import time
from typing import Any, Dict, Optional, Tuple

from capabilities.developer.run_project.command_resolver import CommandResolver
from capabilities.developer.run_project.process_manager import ProcessManager
from capabilities.developer.debug_project.configuration import DebugProjectConfig
from capabilities.developer.debug_project.error_parser import ErrorParser
from capabilities.developer.debug_project.models import DiagnosticReport

logger = logging.getLogger("AURA.Capabilities.DebugProject.TestRunner")


class TestRunner:
    def __init__(self, config: Optional[DebugProjectConfig] = None):
        self.config = config or DebugProjectConfig()
        self.resolver = CommandResolver()
        self.parser = ErrorParser()

    async def run_post_patch_validation(
        self,
        root_path: str,
        original_diagnostic: DiagnosticReport,
    ) -> Tuple[bool, Dict[str, Any]]:
        cmd, p_type, pkg_mgr, port = self.resolver.resolve_command(root_path)

        process_manager = ProcessManager()
        managed_proc = await process_manager.start_process(cmd, cwd=root_path)

        await asyncio.sleep(self.config.test_timeout_sec)
        await managed_proc.poll_state()

        stdout_text = "\n".join(managed_proc.monitor.stdout_lines)
        stderr_text = "\n".join(managed_proc.monitor.stderr_lines)

        await managed_proc.terminate()

        new_diagnostic = self.parser.parse_logs(stdout_text, stderr_text, command=cmd)

        is_resolved = (
            new_diagnostic.error_type != original_diagnostic.error_type or
            new_diagnostic.confidence_score < 0.60 or
            "successfully" in stdout_text.lower() or "ready" in stdout_text.lower()
        )

        test_results = {
            "command_run": cmd,
            "original_error": original_diagnostic.message,
            "new_error": new_diagnostic.message,
            "original_error_resolved": is_resolved,
            "stdout_summary": stdout_text[-200:] if stdout_text else "",
            "stderr_summary": stderr_text[-200:] if stderr_text else "",
            "timestamp": time.time(),
        }

        return is_resolved, test_results

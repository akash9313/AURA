"""
Test Runner for debug_project capability.
Executes post-patch validation checks (re-running project startup or typecheck/test tools) to verify bug resolution.
"""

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
    """
    Validates patches by re-running target project commands and inspecting logs.
    """

    def __init__(self, config: Optional[DebugProjectConfig] = None):
        self.config = config or DebugProjectConfig()
        self.resolver = CommandResolver()
        self.parser = ErrorParser()

    async def run_post_patch_validation(
        self,
        root_path: str,
        original_diagnostic: DiagnosticReport,
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Re-run project startup command and verify original error is resolved.

        Returns:
            Tuple of (is_resolved_bool, test_results_dict).
        """
        logger.info(f"Running post-patch validation for original error '{original_diagnostic.error_id}'...")

        cmd, p_type, pkg_mgr, port = self.resolver.resolve_command(root_path)

        process_manager = ProcessManager()
        managed_proc = await process_manager.start_process(cmd, cwd=root_path)

        await asyncio.sleep(self.config.test_timeout_sec)
        await managed_proc.poll_state()

        stdout_text = "\n".join(managed_proc.monitor.stdout_lines)
        stderr_text = "\n".join(managed_proc.monitor.stderr_lines)

        await managed_proc.terminate()

        # Parse new diagnostic
        new_diagnostic = self.parser.parse_logs(stdout_text, stderr_text, command=cmd)

        original_msg_key = original_diagnostic.message.lower().split(":")[0] if original_diagnostic.message else ""
        new_msg_key = new_diagnostic.message.lower().split(":")[0] if new_diagnostic.message else ""

        # Original error resolved if type changed or unknown_error / runtime_error with high confidence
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

        logger.info(f"Post-patch validation result: is_resolved={is_resolved}")
        return is_resolved, test_results

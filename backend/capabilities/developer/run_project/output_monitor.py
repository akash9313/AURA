"""
Output Monitor for run_project capability.
Parses subprocess stdout and stderr streams in real-time to detect startup events, compilation errors, and process failures.
"""

import logging
import re
from typing import Dict, List, Tuple

logger = logging.getLogger("AURA.Capabilities.RunProject.OutputMonitor")


class OutputMonitor:
    """
    Monitors stdout/stderr logs and classifies process startup state.
    """

    def __init__(self):
        self.stdout_lines: List[str] = []
        self.stderr_lines: List[str] = []

    def append_stdout(self, line: str) -> None:
        if line:
            self.stdout_lines.append(line.strip())

    def append_stderr(self, line: str) -> None:
        if line:
            self.stderr_lines.append(line.strip())

    def analyze_status(self) -> Tuple[bool, bool, str, str]:
        """
        Analyze stdout and stderr buffer.

        Returns:
            Tuple of (is_ready, is_failed, stdout_summary, stderr_summary).
        """
        combined_text = "\n".join(self.stdout_lines + self.stderr_lines).lower()

        # Success readiness signals
        ready_signals = [
            "ready in", "compiled successfully", "webpack compiled",
            "server started", "listening on", "started server",
            "application startup complete", "running on http",
            "press ctrl+c to quit", "sync complete", "vorticity ready"
        ]
        is_ready = any(sig in combined_text for sig in ready_signals)

        # Error failure signals
        failure_signals = [
            "failed to compile", "module not found", "cannot find module",
            "syntaxerror", "unhandledpromiserejection", "address already in use",
            "eaddrinuse", "command failed", "error: ", "fatal: ", "build failed"
        ]
        is_failed = any(sig in combined_text for sig in failure_signals) and not is_ready

        stdout_summary = "\n".join(self.stdout_lines[-10:]) if self.stdout_lines else ""
        stderr_summary = "\n".join(self.stderr_lines[-10:]) if self.stderr_lines else ""

        return is_ready, is_failed, stdout_summary, stderr_summary

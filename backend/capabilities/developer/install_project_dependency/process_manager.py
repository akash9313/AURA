"""
Install Process Manager for install_project_dependency capability.
Executes package installation process asynchronously, monitors stdout/stderr streams, and tracks execution duration.
"""

import asyncio
import logging
import time
from typing import List, Optional, Tuple

from capabilities.developer.install_project_dependency.models import DependencyInstallState

logger = logging.getLogger("AURA.Capabilities.InstallDependency.ProcessManager")


class InstallProcessManager:
    """
    Asynchronous package installation process runner.
    """

    async def execute_install_command(
        self,
        cmd_args: List[str],
        cwd: str,
        timeout_sec: float = 60.0,
    ) -> Tuple[int, str, str, float]:
        """
        Execute command list asynchronously without blocking the AURA runtime.

        Args:
            cmd_args: Command and argument string list.
            cwd: Project directory.
            timeout_sec: Maximum allowed duration.

        Returns:
            Tuple of (exit_code, stdout_str, stderr_str, duration_sec).
        """
        cmd_str = " ".join(cmd_args)
        logger.info(f"Executing installation command: '{cmd_str}' in '{cwd}'...")
        start_time = time.time()

        proc = await asyncio.create_subprocess_exec(
            *cmd_args,
            cwd=cwd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        try:
            stdout_bytes, stderr_bytes = await asyncio.wait_for(proc.communicate(), timeout=timeout_sec)
            duration = time.time() - start_time
            stdout_text = stdout_bytes.decode("utf-8", errors="ignore")
            stderr_text = stderr_bytes.decode("utf-8", errors="ignore")
            exit_code = proc.returncode or 0

            logger.info(f"Installation process completed with exit code {exit_code} in {duration:.3f}s.")
            return exit_code, stdout_text, stderr_text, duration

        except asyncio.TimeoutError:
            duration = time.time() - start_time
            logger.error(f"Installation process timed out after {timeout_sec}s!")
            proc.kill()
            return -1, "", "Installation process timed out", duration

"""
Process Manager for run_project_tests capability.
Executes test process asynchronously with timeout guards and stdout/stderr stream capture.
"""

import asyncio
import logging
import os
import time
from typing import Dict, List, Tuple

logger = logging.getLogger("AURA.Capabilities.RunTests.ProcessManager")


class TestProcessManager:
    """
    Manages subprocess execution for test runners.
    """

    async def execute_test_command(
        self,
        root_path: str,
        cmd_args: List[str],
        timeout_seconds: int = 300,
    ) -> Tuple[int, str, str, float, str]:
        """
        Execute test command.

        Returns:
            Tuple of (exit_code, stdout_str, stderr_str, duration_seconds, status_str).
        """
        start_time = time.time()
        root_path = os.path.abspath(root_path)

        cmd_str = " ".join(cmd_args)
        logger.info(f"Executing test process in '{root_path}': '{cmd_str}' (timeout={timeout_seconds}s)")

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd_args,
                cwd=root_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            try:
                stdout_bytes, stderr_bytes = await asyncio.wait_for(
                    process.communicate(),
                    timeout=float(timeout_seconds),
                )
                duration = time.time() - start_time
                stdout_str = stdout_bytes.decode("utf-8", errors="replace")
                stderr_str = stderr_bytes.decode("utf-8", errors="replace")
                exit_code = process.returncode or 0

                status = "PASSED" if exit_code == 0 else "FAILED"
                logger.info(f"Test process finished with exit code {exit_code} in {duration:.3f}s")
                return exit_code, stdout_str, stderr_str, duration, status

            except asyncio.TimeoutError:
                duration = time.time() - start_time
                logger.error(f"Test process timed out after {timeout_seconds}s!")
                try:
                    process.kill()
                    await process.wait()
                except Exception:
                    pass
                return -1, "", f"Test process timed out after {timeout_seconds}s.", duration, "TIMED_OUT"

        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"Failed to launch test process: {e}")
            return -1, "", str(e), duration, "FAILED"

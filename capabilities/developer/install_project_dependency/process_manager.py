import asyncio
import logging
import time
from typing import List, Optional, Tuple

logger = logging.getLogger("AURA.Capabilities.InstallDependency.ProcessManager")


class InstallProcessManager:
    async def execute_install_command(
        self,
        cmd_args: List[str],
        cwd: str,
        timeout_sec: float = 60.0,
    ) -> Tuple[int, str, str, float]:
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

            return exit_code, stdout_text, stderr_text, duration

        except asyncio.TimeoutError:
            duration = time.time() - start_time
            proc.kill()
            return -1, "", "Installation process timed out", duration

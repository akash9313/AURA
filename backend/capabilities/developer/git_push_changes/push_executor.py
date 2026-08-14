"""
Push Executor for git_push_changes capability.
Executes non-destructive git push operations asynchronously with timeout safety.
"""

import asyncio
import logging
import time
from typing import Optional, Tuple

from capabilities.developer.git_push_changes.configuration import GitPushConfig
from capabilities.developer.git_push_changes.repository import GitPushRepositoryProvider

logger = logging.getLogger("AURA.Capabilities.GitPush.Executor")


class PushExecutor:
    """
    Handles asynchronous Git push execution.
    """

    def __init__(
        self,
        provider: Optional[GitPushRepositoryProvider] = None,
        config: Optional[GitPushConfig] = None,
    ):
        self.provider = provider or GitPushRepositoryProvider()
        self.config = config or GitPushConfig()

    async def execute_push_async(
        self,
        root_path: str,
        remote: str,
        branch: str,
        set_upstream: bool = False,
    ) -> Tuple[bool, str, float]:
        """
        Execute git push asynchronously.

        Returns:
            Tuple of (success_bool, output_text, duration_sec).
        """
        start_time = time.time()
        loop = asyncio.get_running_loop()

        try:
            ok, output = await asyncio.wait_for(
                loop.run_in_executor(
                    None,
                    self.provider.execute_push,
                    root_path,
                    remote,
                    branch,
                    set_upstream,
                ),
                timeout=self.config.push_timeout_sec,
            )
            duration = time.time() - start_time
            return ok, output, duration

        except asyncio.TimeoutError:
            duration = time.time() - start_time
            logger.error(f"Git push process timed out after {self.config.push_timeout_sec}s!")
            return False, "Git push process timed out.", duration

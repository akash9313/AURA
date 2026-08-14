import asyncio
import logging
import time
from typing import Optional, Tuple

from capabilities.developer.git_push_changes.configuration import GitPushConfig
from capabilities.developer.git_push_changes.repository import GitPushRepositoryProvider

logger = logging.getLogger("AURA.Capabilities.GitPush.Executor")


class PushExecutor:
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
            return False, "Git push process timed out.", duration

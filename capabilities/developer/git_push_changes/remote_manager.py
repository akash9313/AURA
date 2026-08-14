import logging
import re
from typing import Dict, Optional, Tuple

from capabilities.developer.git_push_changes.repository import GitPushRepositoryProvider

logger = logging.getLogger("AURA.Capabilities.GitPush.RemoteManager")


class MissingRemoteError(Exception):
    pass


class RemoteManager:
    def __init__(self, provider: Optional[GitPushRepositoryProvider] = None):
        self.provider = provider or GitPushRepositoryProvider()

    def resolve_remote(self, root_path: str, remote_name: str = "origin") -> Tuple[str, str]:
        remotes = self.provider.get_remotes_sanitized(root_path)

        if not remotes:
            raise MissingRemoteError(f"No Git remotes configured in repository '{root_path}'!")

        target = remote_name if remote_name in remotes else list(remotes.keys())[0]
        raw_url = remotes.get(target, "unknown_url")

        sanitized_url = re.sub(r"https?://([^@]+)@", "https://***@", raw_url)
        return target, sanitized_url

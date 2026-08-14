"""
Remote Manager for git_push_changes capability.
Validates Git remotes, extracts remote metadata, and enforces credential sanitization.
"""

import logging
import re
from typing import Dict, Optional, Tuple

from capabilities.developer.git_push_changes.repository import GitPushRepositoryProvider

logger = logging.getLogger("AURA.Capabilities.GitPush.RemoteManager")


class MissingRemoteError(Exception):
    """Raised when target remote does not exist in repository configuration."""
    pass


class RemoteManager:
    """
    Manages Git remotes inspection.
    """

    def __init__(self, provider: Optional[GitPushRepositoryProvider] = None):
        self.provider = provider or GitPushRepositoryProvider()

    def resolve_remote(self, root_path: str, remote_name: str = "origin") -> Tuple[str, str]:
        """
        Resolve remote name and sanitized URL metadata.

        Returns:
            Tuple of (remote_name, sanitized_url).
        """
        remotes = self.provider.get_remotes_sanitized(root_path)

        if not remotes:
            raise MissingRemoteError(f"No Git remotes configured in repository '{root_path}'!")

        target = remote_name if remote_name in remotes else list(remotes.keys())[0]
        raw_url = remotes.get(target, "unknown_url")

        # Guarantee credential sanitization (e.g., https://user:pass@host -> https://***@host)
        sanitized_url = re.sub(r"https?://([^@]+)@", "https://***@", raw_url)

        logger.info(f"Resolved remote '{target}' (URL: {sanitized_url}) for '{root_path}'")
        return target, sanitized_url

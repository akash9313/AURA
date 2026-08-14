"""
Release Provider Interface for publish_release capability.
Defines abstract interface for remote release publishing systems (GitHub, GitLab, Bitbucket).
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple


class ReleaseProvider(ABC):
    """
    Abstract release publishing provider.
    """

    @abstractmethod
    def validate_auth(self, repo_path: str) -> Tuple[bool, str]:
        """Validate provider authentication."""
        pass

    @abstractmethod
    def publish_release(
        self,
        repo_path: str,
        tag_name: str,
        title: str,
        notes: str,
        artifacts: List[str],
        draft: bool = False,
        prerelease: bool = False,
    ) -> Tuple[bool, Optional[str], Optional[str], str]:
        """
        Publish release to remote provider.

        Returns:
            Tuple of (success_bool, remote_release_id, release_url, message_str).
        """
        pass

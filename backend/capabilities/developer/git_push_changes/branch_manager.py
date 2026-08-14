"""
Branch Manager for git_push_changes capability.
Analyzes local and remote branch tracking status, ahead/behind commit counts, and HEAD hashes.
"""

import logging
from dataclasses import dataclass
from typing import Optional, Tuple

from capabilities.developer.git_push_changes.repository import GitPushRepositoryProvider

logger = logging.getLogger("AURA.Capabilities.GitPush.BranchManager")


@dataclass
class BranchStatus:
    """Branch comparison status report."""
    local_branch: str
    remote_name: str
    upstream: str
    local_head: Optional[str]
    remote_head: Optional[str]
    ahead_count: int
    behind_count: int


class BranchManager:
    """
    Analyzes branch state and compare local vs remote history.
    """

    def __init__(self, provider: Optional[GitPushRepositoryProvider] = None):
        self.provider = provider or GitPushRepositoryProvider()

    def analyze_branch_status(
        self,
        root_path: str,
        remote_name: str,
        requested_branch: Optional[str] = None,
    ) -> BranchStatus:
        """
        Inspect current branch and local vs remote commit history.

        Returns:
            BranchStatus dataclass.
        """
        branch = requested_branch or self.provider.get_current_branch(root_path)
        upstream = f"{remote_name}/{branch}"

        local_head = self.provider.get_local_head(root_path)
        remote_head = self.provider.get_remote_head(root_path, remote_name, branch)
        ahead, behind = self.provider.get_ahead_behind_counts(root_path, remote_name, branch)

        status = BranchStatus(
            local_branch=branch,
            remote_name=remote_name,
            upstream=upstream,
            local_head=local_head,
            remote_head=remote_head,
            ahead_count=ahead,
            behind_count=behind,
        )

        logger.info(f"Branch status for '{branch}' vs '{upstream}': Ahead={ahead}, Behind={behind}")
        return status

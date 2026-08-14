"""
Push Policy Evaluator for git_push_changes capability.
Enforces safety rules: uncommitted changes check, behind remote check, ahead count check, and confirmation rules.
"""

import logging
from typing import Optional, Tuple

from capabilities.developer.git_push_changes.branch_manager import BranchStatus
from capabilities.developer.git_push_changes.configuration import GitPushConfig

logger = logging.getLogger("AURA.Capabilities.GitPush.Policy")


class PushPolicy:
    """
    Evaluates push safety rules and policy decisions.
    """

    def __init__(self, config: Optional[GitPushConfig] = None):
        self.config = config or GitPushConfig()

    def evaluate_push_policy(
        self,
        is_clean: bool,
        branch_status: BranchStatus,
        require_confirmation: bool = False,
    ) -> Tuple[bool, str, Optional[str]]:
        """
        Evaluate push policy.

        Returns:
            Tuple of (can_push_bool, decision_status, message_or_error).
        """
        # 1. Uncommitted Changes Guard
        if not is_clean:
            logger.warning("Uncommitted changes exist in working tree. Pausing push.")
            return False, "uncommitted_changes", "Uncommitted changes exist in working tree. Please commit changes before pushing."

        # 2. Behind Remote Conflict Guard
        if branch_status.behind_count > 0:
            logger.warning(f"Local branch '{branch_status.local_branch}' is {branch_status.behind_count} commits behind remote!")
            return False, "behind_remote", f"Local branch '{branch_status.local_branch}' is {branch_status.behind_count} commits behind '{branch_status.upstream}'. Overwriting remote history is forbidden."

        # 3. No Commits To Push Guard
        if branch_status.ahead_count == 0 and branch_status.local_head == branch_status.remote_head:
            logger.info("Local branch and remote branch are up to date.")
            return False, "no_commits_to_push", f"Local branch '{branch_status.local_branch}' is already up to date with '{branch_status.upstream}'."

        # 4. Confirmation Required Guard
        if require_confirmation:
            logger.info("Explicit user confirmation required prior to Git push.")
            return False, "confirmation_required", f"Local branch '{branch_status.local_branch}' is {branch_status.ahead_count} commits ahead of '{branch_status.upstream}'. Push to remote?"

        return True, "proceed", None

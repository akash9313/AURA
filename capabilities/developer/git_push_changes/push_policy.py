import logging
from typing import Optional, Tuple

from capabilities.developer.git_push_changes.branch_manager import BranchStatus
from capabilities.developer.git_push_changes.configuration import GitPushConfig

logger = logging.getLogger("AURA.Capabilities.GitPush.Policy")


class PushPolicy:
    def __init__(self, config: Optional[GitPushConfig] = None):
        self.config = config or GitPushConfig()

    def evaluate_push_policy(
        self,
        is_clean: bool,
        branch_status: BranchStatus,
        require_confirmation: bool = False,
    ) -> Tuple[bool, str, Optional[str]]:
        if not is_clean:
            return False, "uncommitted_changes", "Uncommitted changes exist in working tree. Please commit changes before pushing."

        if branch_status.behind_count > 0:
            return False, "behind_remote", f"Local branch '{branch_status.local_branch}' is {branch_status.behind_count} commits behind '{branch_status.upstream}'. Overwriting remote history is forbidden."

        if branch_status.ahead_count == 0 and branch_status.local_head == branch_status.remote_head:
            return False, "no_commits_to_push", f"Local branch '{branch_status.local_branch}' is already up to date with '{branch_status.upstream}'."

        if require_confirmation:
            return False, "confirmation_required", f"Local branch '{branch_status.local_branch}' is {branch_status.ahead_count} commits ahead of '{branch_status.upstream}'. Push to remote?"

        return True, "proceed", None

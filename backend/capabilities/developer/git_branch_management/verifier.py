"""
Branch Verifier for git_branch_management capability.
Empirically verifies branch creation, branch switching, and branch deletion.
"""

import logging
from typing import Tuple

from capabilities.developer.git_branch_management.repository import GitRepositoryHandler

logger = logging.getLogger("AURA.Capabilities.GitBranch.Verifier")


class BranchVerifier:
    """
    Verifies branch state changes.
    """

    def __init__(self, repo_handler: Optional[GitRepositoryHandler] = None):
        self.repo = repo_handler or GitRepositoryHandler()

    def verify_operation(self, repo_path: str, operation: str, target_branch: str) -> Tuple[bool, str]:
        """
        Verify operation.

        Returns:
            Tuple of (is_verified_bool, status_reason).
        """
        current_branch = self.repo.get_current_branch(repo_path)
        all_branches = self.repo.list_branches(repo_path)

        if operation == "SWITCH_BRANCH":
            if current_branch == target_branch:
                return True, f"Successfully verified current active branch is '{target_branch}'."
            return False, f"Verification failed: current branch is '{current_branch}', expected '{target_branch}'."

        elif operation == "CREATE_BRANCH":
            if target_branch in all_branches:
                return True, f"Successfully verified branch '{target_branch}' exists."
            return False, f"Verification failed: branch '{target_branch}' was not found after creation."

        elif operation == "DELETE_LOCAL_BRANCH":
            if target_branch not in all_branches:
                return True, f"Successfully verified branch '{target_branch}' was deleted."
            return False, f"Verification failed: branch '{target_branch}' still exists after deletion."

        return True, "Operation state verified."

"""
Status Checker for git_branch_management capability.
Inspects repository branch state, working tree cleanliness, and ongoing operation locks.
"""

import logging
from typing import Any, Dict, List, Optional

from capabilities.developer.git_branch_management.conflict_detector import BranchConflictDetector
from capabilities.developer.git_branch_management.models import BranchInfo
from capabilities.developer.git_branch_management.repository import GitRepositoryHandler

logger = logging.getLogger("AURA.Capabilities.GitBranch.StatusChecker")


class BranchStatusChecker:
    """
    Inspects repository branch status.
    """

    def __init__(self, repo_handler: Optional[GitRepositoryHandler] = None, conflict_detector: Optional[BranchConflictDetector] = None):
        self.repo = repo_handler or GitRepositoryHandler()
        self.conflict_detector = conflict_detector or BranchConflictDetector()

    def get_full_status(self, repo_path: str) -> Dict[str, Any]:
        """
        Inspect repository branch state.

        Returns:
            Dictionary containing current_branch, head_commit, working_tree_clean, ongoing_ops, and local_branches.
        """
        current_branch = self.repo.get_current_branch(repo_path)
        head_commit = self.repo.get_head_commit(repo_path)
        is_clean = self.repo.is_working_tree_clean(repo_path)
        ongoing_ops = self.repo.check_ongoing_operations(repo_path)
        branch_names = self.repo.list_branches(repo_path)

        branches: List[BranchInfo] = []
        for name in branch_names:
            is_curr = (name == current_branch)
            is_prot = self.conflict_detector.is_protected_branch(name)
            unmerged = self.repo.has_unmerged_commits(repo_path, name) if not is_curr else False
            branches.append(BranchInfo(
                name=name,
                is_current=is_curr,
                is_protected=is_prot,
                has_unmerged_commits=unmerged,
            ))

        return {
            "current_branch": current_branch,
            "head_commit": head_commit,
            "working_tree_clean": is_clean,
            "ongoing_ops": ongoing_ops,
            "branches": [b.to_dict() for b in branches],
        }

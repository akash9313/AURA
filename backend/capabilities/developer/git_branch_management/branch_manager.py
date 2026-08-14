"""
Branch Manager for git_branch_management capability.
Implements branch creation, branch listing, branch switching, branch deletion, and status inspection.
"""

import logging
from typing import Any, Dict, List, Optional, Tuple

from capabilities.developer.git_branch_management.conflict_detector import BranchConflictDetector
from capabilities.developer.git_branch_management.models import BranchInputParams, BranchManagementResult
from capabilities.developer.git_branch_management.repository import GitRepositoryHandler
from capabilities.developer.git_branch_management.status_checker import BranchStatusChecker
from capabilities.developer.git_branch_management.verifier import BranchVerifier

logger = logging.getLogger("AURA.Capabilities.GitBranch.BranchManager")


class BranchManager:
    """
    Executes branch operations with strict safety guards.
    """

    def __init__(
        self,
        repo_handler: Optional[GitRepositoryHandler] = None,
        conflict_detector: Optional[BranchConflictDetector] = None,
        status_checker: Optional[BranchStatusChecker] = None,
        verifier: Optional[BranchVerifier] = None,
    ):
        self.repo = repo_handler or GitRepositoryHandler()
        self.conflict_detector = conflict_detector or BranchConflictDetector()
        self.status_checker = status_checker or BranchStatusChecker(self.repo, self.conflict_detector)
        self.verifier = verifier or BranchVerifier(self.repo)

    def execute_operation(self, repo_path: str, params: BranchInputParams) -> BranchManagementResult:
        """
        Execute requested branch operation.

        Returns:
            BranchManagementResult payload.
        """
        status_info = self.status_checker.get_full_status(repo_path)
        current_branch = status_info["current_branch"]
        head_commit = status_info["head_commit"]
        is_clean = status_info["working_tree_clean"]
        ongoing_ops = status_info["ongoing_ops"]

        # Check ongoing merge/rebase lock
        if ongoing_ops:
            err_msg = f"Repository is currently in the middle of an ongoing operation: {', '.join(ongoing_ops)}. Finish or abort before running branch management."
            logger.warning(err_msg)
            return BranchManagementResult(
                repository_path=repo_path,
                operation=params.operation,
                current_branch=current_branch,
                head_commit=head_commit,
                working_tree_clean=is_clean,
                conflicts=[err_msg],
                verification_status="BLOCKED",
                status="blocked",
                error=err_msg,
            )

        op = params.operation

        # 1. GET_CURRENT_BRANCH
        if op == "GET_CURRENT_BRANCH":
            return BranchManagementResult(
                repository_path=repo_path,
                operation=op,
                current_branch=current_branch,
                head_commit=head_commit,
                working_tree_clean=is_clean,
                protected_branch=self.conflict_detector.is_protected_branch(current_branch),
                branches=status_info["branches"],
                verification_status="VERIFIED",
                status="completed",
            )

        # 2. LIST_BRANCHES / CHECK_BRANCH_STATUS
        if op in ("LIST_BRANCHES", "CHECK_BRANCH_STATUS"):
            return BranchManagementResult(
                repository_path=repo_path,
                operation=op,
                current_branch=current_branch,
                head_commit=head_commit,
                working_tree_clean=is_clean,
                branches=status_info["branches"],
                verification_status="VERIFIED",
                status="completed",
            )

        # 3. CREATE_BRANCH
        if op == "CREATE_BRANCH":
            branch_name = params.branch_name
            if not branch_name:
                return BranchManagementResult(
                    repository_path=repo_path,
                    operation=op,
                    current_branch=current_branch,
                    status="failed",
                    error="Branch name is required for CREATE_BRANCH operation.",
                )

            valid_ok, valid_err = self.conflict_detector.validate_branch_name(branch_name)
            if not valid_ok:
                return BranchManagementResult(
                    repository_path=repo_path,
                    operation=op,
                    current_branch=current_branch,
                    target_branch=branch_name,
                    status="failed",
                    error=f"Invalid branch name: {valid_err}",
                )

            existing = self.repo.list_branches(repo_path)
            if branch_name in existing:
                return BranchManagementResult(
                    repository_path=repo_path,
                    operation=op,
                    current_branch=current_branch,
                    target_branch=branch_name,
                    status="failed",
                    error=f"Branch '{branch_name}' already exists.",
                )

            create_ok, create_err = self.repo.create_branch(repo_path, branch_name, params.base_branch)
            if not create_ok:
                return BranchManagementResult(
                    repository_path=repo_path,
                    operation=op,
                    current_branch=current_branch,
                    target_branch=branch_name,
                    status="failed",
                    error=f"Git branch creation failed: {create_err}",
                )

            # Automatically switch to newly created branch
            switch_ok, switch_err = self.repo.checkout_branch(repo_path, branch_name)
            new_current = self.repo.get_current_branch(repo_path)
            v_ok, v_msg = self.verifier.verify_operation(repo_path, "CREATE_BRANCH", branch_name)

            return BranchManagementResult(
                repository_path=repo_path,
                operation=op,
                previous_branch=current_branch,
                current_branch=new_current,
                target_branch=branch_name,
                base_branch=params.base_branch or current_branch,
                head_commit=self.repo.get_head_commit(repo_path),
                working_tree_clean=is_clean,
                verification_status="VERIFIED" if v_ok else "FAILED",
                status="completed" if v_ok else "failed",
            )

        # 4. SWITCH_BRANCH
        if op == "SWITCH_BRANCH":
            branch_name = params.branch_name
            if not branch_name:
                return BranchManagementResult(
                    repository_path=repo_path,
                    operation=op,
                    current_branch=current_branch,
                    status="failed",
                    error="Branch name is required for SWITCH_BRANCH operation.",
                )

            if current_branch == branch_name:
                return BranchManagementResult(
                    repository_path=repo_path,
                    operation=op,
                    previous_branch=current_branch,
                    current_branch=current_branch,
                    target_branch=branch_name,
                    head_commit=head_commit,
                    working_tree_clean=is_clean,
                    verification_status="VERIFIED",
                    status="completed",
                )

            # DIRTY WORKTREE SAFETY GUARD: Check if worktree is clean
            if not is_clean:
                conflict_msg = f"Branch switch blocked: working tree has uncommitted modifications that could be lost or cause checkout conflicts when switching from '{current_branch}' to '{branch_name}'."
                logger.warning(conflict_msg)
                return BranchManagementResult(
                    repository_path=repo_path,
                    operation=op,
                    previous_branch=current_branch,
                    current_branch=current_branch,
                    target_branch=branch_name,
                    working_tree_clean=False,
                    conflicts=[conflict_msg],
                    verification_status="BLOCKED",
                    status="blocked",
                    error=conflict_msg,
                )

            switch_ok, switch_err = self.repo.checkout_branch(repo_path, branch_name)
            if not switch_ok:
                return BranchManagementResult(
                    repository_path=repo_path,
                    operation=op,
                    previous_branch=current_branch,
                    current_branch=current_branch,
                    target_branch=branch_name,
                    status="failed",
                    error=f"Git checkout failed: {switch_err}",
                )

            new_current = self.repo.get_current_branch(repo_path)
            v_ok, v_msg = self.verifier.verify_operation(repo_path, "SWITCH_BRANCH", branch_name)

            return BranchManagementResult(
                repository_path=repo_path,
                operation=op,
                previous_branch=current_branch,
                current_branch=new_current,
                target_branch=branch_name,
                head_commit=self.repo.get_head_commit(repo_path),
                working_tree_clean=is_clean,
                verification_status="VERIFIED" if v_ok else "FAILED",
                status="completed" if v_ok else "failed",
            )

        # 5. DELETE_LOCAL_BRANCH
        if op == "DELETE_LOCAL_BRANCH":
            branch_name = params.branch_name
            if not branch_name:
                return BranchManagementResult(
                    repository_path=repo_path,
                    operation=op,
                    current_branch=current_branch,
                    status="failed",
                    error="Branch name is required for DELETE_LOCAL_BRANCH operation.",
                )

            # Safety Guard 1: Cannot delete active branch
            if branch_name == current_branch:
                return BranchManagementResult(
                    repository_path=repo_path,
                    operation=op,
                    current_branch=current_branch,
                    target_branch=branch_name,
                    status="failed",
                    error=f"Cannot delete active current branch '{branch_name}'. Switch to another branch first.",
                )

            # Safety Guard 2: Protected branch check
            if self.conflict_detector.is_protected_branch(branch_name):
                return BranchManagementResult(
                    repository_path=repo_path,
                    operation=op,
                    current_branch=current_branch,
                    target_branch=branch_name,
                    protected_branch=True,
                    status="failed",
                    error=f"Refusing to delete protected branch '{branch_name}'.",
                )

            # Safety Guard 3: Unmerged commits check
            has_unmerged = self.repo.has_unmerged_commits(repo_path, branch_name)
            if has_unmerged and not (params.force and params.confirm):
                msg = f"Branch '{branch_name}' has unmerged commits. Deletion requires explicit force and confirmation."
                return BranchManagementResult(
                    repository_path=repo_path,
                    operation=op,
                    current_branch=current_branch,
                    target_branch=branch_name,
                    conflicts=[msg],
                    verification_status="BLOCKED",
                    status="blocked",
                    error=msg,
                )

            del_ok, del_err = self.repo.delete_branch(repo_path, branch_name, force=params.force)
            if not del_ok:
                return BranchManagementResult(
                    repository_path=repo_path,
                    operation=op,
                    current_branch=current_branch,
                    target_branch=branch_name,
                    status="failed",
                    error=f"Git branch deletion failed: {del_err}",
                )

            v_ok, v_msg = self.verifier.verify_operation(repo_path, "DELETE_LOCAL_BRANCH", branch_name)

            return BranchManagementResult(
                repository_path=repo_path,
                operation=op,
                current_branch=current_branch,
                target_branch=branch_name,
                head_commit=head_commit,
                verification_status="VERIFIED" if v_ok else "FAILED",
                status="completed" if v_ok else "failed",
            )

        return BranchManagementResult(
            repository_path=repo_path,
            operation=op,
            current_branch=current_branch,
            status="failed",
            error=f"Unsupported operation '{op}'.",
        )

"""
Commit Executor for git_commit_changes capability.
Validates file safety boundaries, stages selected files, and executes Git commit operations.
"""

import logging
import os
from typing import List, Optional, Tuple

from capabilities.developer.git_commit_changes.repository import GitRepositoryProvider
from capabilities.developer.git_commit_changes.status import GitStatusReport

logger = logging.getLogger("AURA.Capabilities.GitCommit.Executor")


class PathTraversalError(Exception):
    """Raised when file path attempts path traversal outside repository root."""
    pass


class CommitExecutor:
    """
    Handles file staging and git commit execution.
    """

    def __init__(self, provider: Optional[GitRepositoryProvider] = None):
        self.provider = provider or GitRepositoryProvider()

    def stage_and_commit(
        self,
        root_path: str,
        status_report: GitStatusReport,
        message: str,
        files_to_include: Optional[List[str]] = None,
        include_all: bool = False,
    ) -> Tuple[bool, Optional[str], List[str], List[str]]:
        """
        Stage files and create Git commit.

        Returns:
            Tuple of (success_bool, commit_hash, files_committed, files_excluded).
        """
        root_path = os.path.abspath(root_path)

        # Determine files to stage
        staged_files: List[str] = []
        excluded_files: List[str] = []

        all_candidates = set(
            status_report.staged_files +
            status_report.unstaged_files +
            status_report.untracked_files +
            status_report.modified_files
        )

        if files_to_include:
            for f in files_to_include:
                clean_f = self._validate_and_normalize_path(root_path, f)
                if clean_f in all_candidates or os.path.exists(os.path.join(root_path, clean_f)):
                    staged_files.append(clean_f)
            excluded_files = [f for f in all_candidates if f not in staged_files]
        elif include_all or not status_report.staged_files:
            staged_files = list(all_candidates)
        else:
            staged_files = list(status_report.staged_files)

        if not staged_files:
            logger.warning(f"No files selected for staging in '{root_path}'")
            return False, None, [], list(all_candidates)

        # Stage files via Git
        ok_stage = self.provider.stage_files(root_path, staged_files)
        if not ok_stage:
            logger.error(f"Failed to stage files in '{root_path}'")
            return False, None, [], staged_files

        # Create commit
        ok_commit, commit_hash, output = self.provider.create_commit(root_path, message)
        if not ok_commit:
            logger.error(f"Failed to create Git commit: {output}")
            return False, None, [], staged_files

        logger.info(f"Successfully created commit {commit_hash} with {len(staged_files)} files in '{root_path}'")
        return True, commit_hash, staged_files, excluded_files

    def _validate_and_normalize_path(self, root_path: str, file_path: str) -> str:
        """Validate path stays strictly inside repository root to prevent path traversal."""
        abs_root = os.path.abspath(root_path)
        abs_target = os.path.abspath(os.path.join(abs_root, file_path))

        if not abs_target.startswith(abs_root):
            raise PathTraversalError(f"Security boundary violation: path '{file_path}' attempts traversal outside repository root!")

        return os.path.relpath(abs_target, abs_root).replace("\\", "/")

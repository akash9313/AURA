"""
Git Repository Provider for git_commit_changes capability.
Executes structured safe Git commands without invoking arbitrary shell text or destructive operations.
"""

import logging
import os
import subprocess
from typing import List, Optional, Tuple

logger = logging.getLogger("AURA.Capabilities.GitCommit.Repository")


class InvalidGitRepositoryError(Exception):
    """Raised when target directory is not a valid Git repository."""
    pass


class GitRepositoryProvider:
    """
    Executes structured safe Git operations.
    """

    def is_git_repository(self, root_path: str) -> bool:
        """Check if directory is a valid Git repository root."""
        if not os.path.isdir(root_path):
            return False

        # Direct .git check
        git_dir = os.path.join(root_path, ".git")
        if os.path.exists(git_dir):
            return True

        # Ensure git top level matches root_path exactly
        res_top = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=root_path,
            capture_output=True,
            text=True,
        )
        if res_top.returncode == 0 and res_top.stdout.strip():
            top = os.path.abspath(res_top.stdout.strip())
            abs_root = os.path.abspath(root_path)
            return abs_root.lower() == top.lower()

        return False

    def get_current_branch(self, root_path: str) -> str:
        """Get current branch name."""
        res = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=root_path,
            capture_output=True,
            text=True,
        )
        branch = res.stdout.strip() if res.returncode == 0 else ""
        return branch or "HEAD"

    def get_status_porcelain(self, root_path: str) -> str:
        """Run git status --porcelain."""
        res = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=root_path,
            capture_output=True,
            text=True,
        )
        return res.stdout if res.returncode == 0 else ""

    def get_diff(self, root_path: str, staged: bool = False) -> str:
        """Get git diff output."""
        args = ["git", "diff", "--staged"] if staged else ["git", "diff"]
        res = subprocess.run(
            args,
            cwd=root_path,
            capture_output=True,
            text=True,
        )
        return res.stdout if res.returncode == 0 else ""

    def stage_files(self, root_path: str, files: List[str]) -> bool:
        """Stage specified relative file paths using git add."""
        if not files:
            return True
        args = ["git", "add"] + files
        res = subprocess.run(
            args,
            cwd=root_path,
            capture_output=True,
            text=True,
        )
        return res.returncode == 0

    def create_commit(self, root_path: str, message: str) -> Tuple[bool, str, str]:
        """
        Create git commit with message.

        Returns:
            Tuple of (success_bool, commit_hash, output_text).
        """
        res = subprocess.run(
            ["git", "commit", "-m", message],
            cwd=root_path,
            capture_output=True,
            text=True,
        )
        if res.returncode == 0:
            latest = self.get_latest_commit(root_path)
            h = latest.get("hash", "")
            return True, h, res.stdout
        return False, "", res.stderr or res.stdout

    def get_latest_commit(self, root_path: str) -> dict:
        """Get info on latest commit via git log -1."""
        res = subprocess.run(
            ["git", "log", "-1", '--format=%H|%s|%an'],
            cwd=root_path,
            capture_output=True,
            text=True,
        )
        if res.returncode == 0 and res.stdout.strip():
            parts = res.stdout.strip().split("|")
            return {
                "hash": parts[0] if len(parts) > 0 else "",
                "message": parts[1] if len(parts) > 1 else "",
                "author": parts[2] if len(parts) > 2 else "",
            }
        return {}

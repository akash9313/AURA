"""
Git Repository Handler for git_branch_management capability.
Provides low-level subprocess interactions with Git executable.
"""

import logging
import os
import subprocess
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("AURA.Capabilities.GitBranch.Repository")


class GitRepositoryHandler:
    """
    Executes Git subprocess operations for branch management.
    """

    def run_git(self, repo_path: str, args: List[str]) -> Tuple[int, str, str]:
        """Run a git command line."""
        try:
            res = subprocess.run(
                ["git"] + args,
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=20,
            )
            return res.returncode, res.stdout.strip(), res.stderr.strip()
        except Exception as e:
            return 1, "", str(e)

    def is_git_repo(self, repo_path: str) -> bool:
        code, out, _ = self.run_git(repo_path, ["rev-parse", "--is-inside-work-tree"])
        return code == 0 and out == "true"

    def get_current_branch(self, repo_path: str) -> str:
        code, out, _ = self.run_git(repo_path, ["rev-parse", "--abbrev-ref", "HEAD"])
        return out if code == 0 else "HEAD"

    def get_head_commit(self, repo_path: str) -> str:
        code, out, _ = self.run_git(repo_path, ["rev-parse", "HEAD"])
        return out if code == 0 else ""

    def is_working_tree_clean(self, repo_path: str) -> bool:
        code, out, _ = self.run_git(repo_path, ["status", "--porcelain"])
        return code == 0 and len(out) == 0

    def list_branches(self, repo_path: str) -> List[str]:
        code, out, _ = self.run_git(repo_path, ["branch", "--format=%(refname:short)"])
        if code == 0 and out:
            return [b.strip() for b in out.splitlines() if b.strip()]
        return []

    def check_ongoing_operations(self, repo_path: str) -> List[str]:
        """Detect ongoing merge, rebase, cherry-pick, revert, or bisect state."""
        git_dir = os.path.join(os.path.abspath(repo_path), ".git")
        if not os.path.isdir(git_dir):
            code, out, _ = self.run_git(repo_path, ["rev-parse", "--git-dir"])
            if code == 0 and out:
                git_dir = os.path.abspath(out)

        ongoing = []
        if os.path.exists(os.path.join(git_dir, "MERGE_HEAD")):
            ongoing.append("merge")
        if os.path.exists(os.path.join(git_dir, "rebase-apply")) or os.path.exists(os.path.join(git_dir, "rebase-merge")):
            ongoing.append("rebase")
        if os.path.exists(os.path.join(git_dir, "CHERRY_PICK_HEAD")):
            ongoing.append("cherry-pick")
        if os.path.exists(os.path.join(git_dir, "REVERT_HEAD")):
            ongoing.append("revert")
        if os.path.exists(os.path.join(git_dir, "BISECT_LOG")):
            ongoing.append("bisect")
        return ongoing

    def create_branch(self, repo_path: str, branch_name: str, start_point: Optional[str] = None) -> Tuple[bool, str]:
        cmd = ["branch", branch_name]
        if start_point:
            cmd.append(start_point)
        code, out, err = self.run_git(repo_path, cmd)
        return (code == 0, err if code != 0 else out)

    def checkout_branch(self, repo_path: str, branch_name: str) -> Tuple[bool, str]:
        code, out, err = self.run_git(repo_path, ["checkout", branch_name])
        return (code == 0, err if code != 0 else out)

    def delete_branch(self, repo_path: str, branch_name: str, force: bool = False) -> Tuple[bool, str]:
        flag = "-D" if force else "-d"
        code, out, err = self.run_git(repo_path, ["branch", flag, branch_name])
        return (code == 0, err if code != 0 else out)

    def has_unmerged_commits(self, repo_path: str, branch_name: str, base_branch: str = "HEAD") -> bool:
        """Check if branch_name has commits not merged into base_branch."""
        code, out, _ = self.run_git(repo_path, ["log", f"{base_branch}..{branch_name}", "--oneline"])
        return code == 0 and len(out) > 0

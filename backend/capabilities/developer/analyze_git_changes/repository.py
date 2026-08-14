"""
Git Analysis Repository for analyze_git_changes capability.
Executes read-only Git subprocess commands to fetch diffs, status, and commit refs.
Strictly READ-ONLY!
"""

import logging
import subprocess
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("AURA.Capabilities.GitAnalysis.Repository")


class GitAnalysisRepository:
    """
    Executes read-only Git commands.
    """

    def run_git(self, repo_path: str, args: List[str]) -> Tuple[int, str, str]:
        """Run a read-only git command."""
        try:
            res = subprocess.run(
                ["git"] + args,
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=20,
            )
            return res.returncode, res.stdout, res.stderr
        except Exception as e:
            return 1, "", str(e)

    def get_current_branch(self, repo_path: str) -> str:
        code, out, _ = self.run_git(repo_path, ["rev-parse", "--abbrev-ref", "HEAD"])
        return out.strip() if code == 0 else "HEAD"

    def get_upstream(self, repo_path: str) -> Optional[str]:
        code, out, _ = self.run_git(repo_path, ["rev-parse", "--abbrev-ref", "@{upstream}"])
        return out.strip() if code == 0 else None

    def get_status_records(self, repo_path: str) -> List[Tuple[str, str]]:
        """
        Get status porcelain records: list of (status_code, filename).
        """
        code, out, _ = self.run_git(repo_path, ["status", "--porcelain"])
        records = []
        if code == 0 and out:
            for line in out.splitlines():
                if len(line) >= 4:
                    st = line[:2]
                    fn = line[3:].strip()
                    records.append((st, fn))
        return records

    def get_diff(self, repo_path: str, scope: str = "WORKTREE", commit_range: Optional[str] = None, specific_files: Optional[List[str]] = None) -> str:
        """
        Fetch git diff text according to scope.
        """
        cmd = ["diff"]

        if scope == "STAGED":
            cmd.append("--staged")
        elif scope == "COMMIT" and commit_range:
            cmd = ["show", "--format=", commit_range]
        elif scope in ("COMMIT_RANGE", "BRANCH_RANGE") and commit_range:
            cmd = ["diff", commit_range]

        if specific_files:
            cmd.append("--")
            cmd.extend(specific_files)

        code, out, _ = self.run_git(repo_path, cmd)
        return out if code == 0 else ""

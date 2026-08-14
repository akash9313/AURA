"""
Diff Analyzer for review_code_changes capability.
Resolves modified/created files and git diff outputs across working tree, staged, latest commit, or specific files.
"""

import logging
import os
import subprocess
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger("AURA.Capabilities.ReviewCode.DiffAnalyzer")


class DiffAnalyzer:
    """
    Analyzes repository diffs without modifying files.
    """

    def analyze_scope_and_diff(
        self,
        root_path: str,
        review_scope: str = "working_tree",
        specific_files: Optional[List[str]] = None,
        commit_hash: Optional[str] = None,
        commit_range: Optional[str] = None,
    ) -> Tuple[List[str], Dict[str, str], str]:
        """
        Analyze changed files and extract diff snippets.

        Returns:
            Tuple of (changed_files_list, file_contents_dict, raw_diff_text).
        """
        root_path = os.path.abspath(root_path)

        if not os.path.isdir(root_path):
            return [], {}, ""

        changed_files: List[str] = []
        raw_diff: str = ""
        file_contents: Dict[str, str] = {}

        is_git = self._is_git_repo(root_path)

        if specific_files:
            for f in specific_files:
                clean_f = os.path.relpath(os.path.abspath(os.path.join(root_path, f)), root_path).replace("\\", "/")
                if os.path.exists(os.path.join(root_path, clean_f)):
                    changed_files.append(clean_f)
        elif is_git:
            if review_scope == "staged":
                changed_files, raw_diff = self._get_staged_changes(root_path)
            elif review_scope == "latest_commit" or commit_hash:
                changed_files, raw_diff = self._get_commit_changes(root_path, commit_hash or "HEAD")
            elif review_scope == "commit_range" and commit_range:
                changed_files, raw_diff = self._get_range_changes(root_path, commit_range)
            else:  # "working_tree"
                changed_files, raw_diff = self._get_working_tree_changes(root_path)

        # Fallback: if not a git repo or diff empty, scan source files inside root_path
        if not changed_files:
            for item in os.listdir(root_path):
                if item.endswith((".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".dart")) and not item.startswith("."):
                    changed_files.append(item)

        # Read contents of changed files cleanly
        for f in changed_files:
            abs_p = os.path.join(root_path, f)
            if os.path.isfile(abs_p):
                try:
                    with open(abs_p, "r", encoding="utf-8") as file_handle:
                        file_contents[f] = file_handle.read()
                except Exception as e:
                    logger.debug(f"Error reading file '{f}': {e}")

        logger.info(f"Diff Analysis resolved {len(changed_files)} files for review scope '{review_scope}' in '{root_path}'")
        return changed_files, file_contents, raw_diff

    def _is_git_repo(self, root_path: str) -> bool:
        """Check if root_path itself is a valid git repository or explicitly configured git working tree."""
        if os.path.exists(os.path.join(root_path, ".git")):
            return True
        res = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=root_path, capture_output=True, text=True)
        if res.returncode != 0:
            return False
        res_top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=root_path, capture_output=True, text=True)
        if res_top.returncode == 0:
            git_root = os.path.abspath(res_top.stdout.strip())
            abs_root = os.path.abspath(root_path)
            if git_root == abs_root:
                return True
        return False

    def _get_working_tree_changes(self, root_path: str) -> Tuple[List[str], str]:
        res_stat = subprocess.run(["git", "status", "--porcelain"], cwd=root_path, capture_output=True, text=True)
        files: List[str] = []
        if res_stat.returncode == 0:
            for line in res_stat.stdout.splitlines():
                if len(line) >= 4:
                    fname = line[3:].strip()
                    if "->" in fname:
                        fname = fname.split("->")[-1].strip()
                    files.append(fname)
        res_diff = subprocess.run(["git", "diff"], cwd=root_path, capture_output=True, text=True)
        diff_text = res_diff.stdout if res_diff.returncode == 0 else ""
        return files, diff_text

    def _get_staged_changes(self, root_path: str) -> Tuple[List[str], str]:
        res_stat = subprocess.run(["git", "diff", "--staged", "--name-only"], cwd=root_path, capture_output=True, text=True)
        files = res_stat.stdout.splitlines() if res_stat.returncode == 0 else []
        res_diff = subprocess.run(["git", "diff", "--staged"], cwd=root_path, capture_output=True, text=True)
        diff_text = res_diff.stdout if res_diff.returncode == 0 else ""
        return files, diff_text

    def _get_commit_changes(self, root_path: str, commit: str) -> Tuple[List[str], str]:
        res_stat = subprocess.run(["git", "show", "--name-only", "--oneline", commit], cwd=root_path, capture_output=True, text=True)
        files = res_stat.stdout.splitlines()[1:] if res_stat.returncode == 0 and len(res_stat.stdout.splitlines()) > 1 else []
        res_diff = subprocess.run(["git", "show", commit], cwd=root_path, capture_output=True, text=True)
        diff_text = res_diff.stdout if res_diff.returncode == 0 else ""
        return files, diff_text

    def _get_range_changes(self, root_path: str, commit_range: str) -> Tuple[List[str], str]:
        res_stat = subprocess.run(["git", "diff", "--name-only", commit_range], cwd=root_path, capture_output=True, text=True)
        files = res_stat.stdout.splitlines() if res_stat.returncode == 0 else []
        res_diff = subprocess.run(["git", "diff", commit_range], cwd=root_path, capture_output=True, text=True)
        diff_text = res_diff.stdout if res_diff.returncode == 0 else ""
        return files, diff_text

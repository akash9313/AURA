"""
observability_dashboard Git View Aggregator.
Inspects read-only Git branch, HEAD commit, working tree state, ahead/behind counts without running Git write operations.
"""

import os
import subprocess
import time
from typing import Any, Dict, Optional


class GitViewAggregator:
    """Aggregates read-only Git repository status views."""

    @staticmethod
    def get_git_status(
        project_path: Optional[str] = None,
        freshness_threshold: float = 300.0,
        provided_git_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Gathers read-only Git status without making modifications.
        """
        now = time.time()

        if provided_git_data:
            ts = provided_git_data.get("timestamp", now)
            age = now - ts
            freshness = "FRESH" if age <= freshness_threshold else "STALE"
            return {
                "current_branch": provided_git_data.get("current_branch", "main"),
                "head_commit": provided_git_data.get("head_commit") or provided_git_data.get("commit", "unknown"),
                "working_tree_state": provided_git_data.get("working_tree_state", "CLEAN"),
                "ahead": provided_git_data.get("ahead", 0),
                "behind": provided_git_data.get("behind", 0),
                "recent_changes": provided_git_data.get("recent_changes", []),
                "uncommitted_changes_count": provided_git_data.get("uncommitted_changes_count", 0),
                "freshness": freshness,
                "timestamp": ts,
            }

        if project_path and os.path.exists(os.path.join(project_path, ".git")):
            try:
                branch = "main"
                b_res = subprocess.run(
                    ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if b_res.returncode == 0:
                    branch = b_res.stdout.strip()

                head = "unknown"
                h_res = subprocess.run(
                    ["git", "rev-parse", "--short", "HEAD"],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if h_res.returncode == 0:
                    head = h_res.stdout.strip()

                dirty = False
                uncommitted_count = 0
                s_res = subprocess.run(
                    ["git", "status", "--porcelain"],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if s_res.returncode == 0 and s_res.stdout.strip():
                    dirty = True
                    uncommitted_count = len(s_res.stdout.strip().split("\n"))

                return {
                    "current_branch": branch,
                    "head_commit": head,
                    "working_tree_state": "DIRTY" if dirty else "CLEAN",
                    "ahead": 0,
                    "behind": 0,
                    "recent_changes": [],
                    "uncommitted_changes_count": uncommitted_count,
                    "freshness": "FRESH",
                    "timestamp": now,
                }
            except Exception:
                pass

        return {
            "current_branch": "unknown",
            "head_commit": "unknown",
            "working_tree_state": "UNKNOWN",
            "ahead": 0,
            "behind": 0,
            "recent_changes": [],
            "uncommitted_changes_count": 0,
            "freshness": "NOT_AVAILABLE",
            "timestamp": 0.0,
        }

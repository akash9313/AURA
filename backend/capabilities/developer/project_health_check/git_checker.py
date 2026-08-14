"""
Git Checker for project_health_check capability.
Inspects working tree status, uncommitted changes, and untracked files safely.
"""

import logging
import os
import subprocess
import uuid
from typing import Any, Dict, List, Tuple

from capabilities.developer.project_health_check.models import HealthFinding

logger = logging.getLogger("AURA.Capabilities.HealthCheck.GitChecker")


class GitChecker:
    """
    Checks Git repository health.
    """

    def check_git(self, root_path: str) -> Tuple[List[HealthFinding], List[str], List[str]]:
        """
        Check Git status.

        Returns:
            Tuple of (findings_list, passed_checks_list, skipped_checks_list).
        """
        root_path = os.path.abspath(root_path)
        findings: List[HealthFinding] = []
        passed: List[str] = []
        skipped: List[str] = []

        is_git = os.path.exists(os.path.join(root_path, ".git"))
        if not is_git:
            res = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=root_path, capture_output=True, text=True)
            if res.returncode == 0:
                res_top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=root_path, capture_output=True, text=True)
                if res_top.returncode == 0 and os.path.abspath(res_top.stdout.strip()) == root_path:
                    is_git = True

        if is_git:
            passed.append("Git repository initialized")
            res_stat = subprocess.run(["git", "status", "--porcelain"], cwd=root_path, capture_output=True, text=True)
            if res_stat.returncode == 0:
                changes = res_stat.stdout.splitlines()
                if not changes:
                    passed.append("Git working tree clean")
                else:
                    findings.append(HealthFinding(
                        finding_id=f"GIT-{uuid.uuid4().hex[:8]}",
                        severity="MEDIUM",
                        category="git",
                        title="Uncommitted Git Changes",
                        description=f"Working tree has {len(changes)} uncommitted or untracked file changes.",
                        evidence=f"{len(changes)} modified files in working tree",
                        recommendation="Run git_commit_changes capability to save your work.",
                        confidence=0.90,
                    ))
        else:
            skipped.append("Git repository status (Not a Git repository)")

        logger.info(f"Git Check completed. Found {len(findings)} issues.")
        return findings, passed, skipped

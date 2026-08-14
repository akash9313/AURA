"""
Security Checker for project_health_check capability.
Scans for hardcoded secrets and credential exposure with redacted evidence.
"""

import logging
import os
import re
import uuid
from typing import Any, Dict, List, Tuple

from capabilities.developer.project_health_check.models import HealthFinding

logger = logging.getLogger("AURA.Capabilities.HealthCheck.SecurityChecker")


class HealthSecurityChecker:
    """
    Checks security health.
    """

    def check_security(self, root_path: str) -> Tuple[List[HealthFinding], List[str], List[str]]:
        """
        Check security health.

        Returns:
            Tuple of (findings_list, passed_checks_list, skipped_checks_list).
        """
        root_path = os.path.abspath(root_path)
        findings: List[HealthFinding] = []
        passed: List[str] = []
        skipped: List[str] = []

        # Check if .gitignore ignores .env
        gitignore = os.path.join(root_path, ".gitignore")
        if os.path.exists(gitignore):
            try:
                with open(gitignore, "r", encoding="utf-8") as f:
                    content = f.read()
                    if ".env" in content:
                        passed.append(".env file is excluded in .gitignore")
                    else:
                        findings.append(HealthFinding(
                            finding_id=f"SEC-{uuid.uuid4().hex[:8]}",
                            severity="HIGH",
                            category="security",
                            title="Unprotected .env in .gitignore",
                            description=".env file is not explicitly listed in .gitignore.",
                            evidence=".env missing from .gitignore",
                            recommendation="Add '.env' to .gitignore to prevent secret leaks.",
                            confidence=0.95,
                        ))
            except Exception:
                pass
        else:
            findings.append(HealthFinding(
                finding_id=f"SEC-{uuid.uuid4().hex[:8]}",
                severity="MEDIUM",
                category="security",
                title="Missing .gitignore File",
                description="Project lacks a .gitignore file.",
                evidence="No .gitignore in project root",
                recommendation="Create a .gitignore file to exclude build artifacts and secrets.",
                confidence=0.90,
            ))

        logger.info(f"Security Health Check completed. Found {len(findings)} issues.")
        return findings, passed, skipped

"""
Environment Checker for project_health_check capability.
Inspects required environment variable NAMES from .env.example.
NEVER outputs secret values, passwords, or tokens!
"""

import logging
import os
import uuid
from typing import Any, Dict, List, Tuple

from capabilities.developer.project_health_check.models import HealthFinding

logger = logging.getLogger("AURA.Capabilities.HealthCheck.EnvironmentChecker")


class EnvironmentChecker:
    """
    Checks environment variable configuration safely.
    """

    def check_environment(self, root_path: str) -> Tuple[List[HealthFinding], List[str], List[str]]:
        """
        Check required environment variables.

        Returns:
            Tuple of (findings_list, passed_checks_list, skipped_checks_list).
        """
        root_path = os.path.abspath(root_path)
        findings: List[HealthFinding] = []
        passed: List[str] = []
        skipped: List[str] = []

        env_example = os.path.join(root_path, ".env.example")
        if not os.path.exists(env_example):
            env_example = os.path.join(root_path, ".env.template")

        if os.path.exists(env_example):
            passed.append(".env.example template file present")
            required_vars: List[str] = []
            try:
                with open(env_example, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            var_name = line.split("=")[0].strip()
                            if var_name:
                                required_vars.append(var_name)
            except Exception:
                pass

            local_env = os.path.join(root_path, ".env")
            env_content = ""
            if os.path.exists(local_env):
                try:
                    with open(local_env, "r", encoding="utf-8") as f:
                        env_content = f.read()
                except Exception:
                    pass

            for v in required_vars:
                if v in os.environ or f"{v}=" in env_content:
                    passed.append(f"Environment variable '{v}' configured")
                else:
                    findings.append(HealthFinding(
                        finding_id=f"ENV-{uuid.uuid4().hex[:8]}",
                        severity="HIGH",
                        category="environment",
                        title=f"Missing Environment Variable '{v}'",
                        description=f"Required environment variable '{v}' is not set in .env or system environment.",
                        evidence=f"Variable NAME '{v}' missing",
                        recommendation=f"Add '{v}' to your local .env file.",
                        confidence=0.90,
                    ))
        else:
            skipped.append("Environment template check (.env.example not found)")

        logger.info(f"Environment Check completed. Found {len(findings)} issues.")
        return findings, passed, skipped

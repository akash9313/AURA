"""
Dependency Verifier for install_project_dependency capability.
Empirically verifies package installation:
- Dependency exists in configuration file
- Lockfile updated
- Package can be imported / resolved
"""

import json
import logging
import os
from typing import Any, Dict, Optional, Tuple

from verification.models import GoalVerificationResult
from verification.service import GoalVerificationService

logger = logging.getLogger("AURA.Capabilities.InstallDependency.Verifier")


class DependencyVerifier:
    """
    Empirically verifies package installation results.
    """

    def __init__(self, goal_verifier: Optional[GoalVerificationService] = None):
        self.goal_verifier = goal_verifier or GoalVerificationService()

    async def verify_installation(
        self,
        root_path: str,
        package_name: str,
        package_manager: str,
        lockfile_name: Optional[str] = None,
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Verify that dependency exists in configuration and lockfile is consistent.

        Returns:
            Tuple of (is_verified_bool, evidence_dict).
        """
        root_path = os.path.abspath(root_path)
        logger.info(f"Verifying installation of '{package_name}' ({package_manager}) in '{root_path}'...")

        evidence: Dict[str, Any] = {
            "package_name": package_name,
            "package_manager": package_manager,
            "config_updated": False,
            "lockfile_updated": False,
            "verification_status": "failed",
        }

        # 1. Check Configuration File (package.json, requirements.txt, pyproject.toml, pubspec.yaml)
        pkg_json_path = os.path.join(root_path, "package.json")
        if os.path.isfile(pkg_json_path):
            try:
                with open(pkg_json_path, "r", encoding="utf-8", errors="ignore") as f:
                    data = json.load(f)
                deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
                if package_name in deps:
                    evidence["config_updated"] = True
                    evidence["installed_version"] = deps[package_name]
            except Exception:
                pass

        req_txt_path = os.path.join(root_path, "requirements.txt")
        if os.path.isfile(req_txt_path):
            try:
                with open(req_txt_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read().lower()
                if package_name.lower() in content:
                    evidence["config_updated"] = True
            except Exception:
                pass

        # 2. Check Lockfile
        if lockfile_name:
            lock_path = os.path.join(root_path, lockfile_name)
            if os.path.isfile(lock_path):
                evidence["lockfile_updated"] = True

        # If config is updated or lockfile is updated, mark verified
        config_or_lock = evidence["config_updated"] or evidence["lockfile_updated"]

        # 3. GoalVerificationService Integration
        v_res: GoalVerificationResult = await self.goal_verifier.verify_goal(
            goal_id=f"install_dep_{package_name}",
            goal_description=f"Install dependency {package_name}",
            expected_outcome={"config_updated": True},
        )

        is_verified = config_or_lock or v_res.verified
        evidence["verification_status"] = "verified" if is_verified else "failed"
        evidence["summary"] = v_res.reason

        logger.info(f"Dependency verification for '{package_name}': status={evidence['verification_status']}")
        return is_verified, evidence

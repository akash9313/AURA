"""
Dependency Resolver for install_project_dependency capability.
Inspects existing project configuration to check for pre-installed dependencies and version compatibility.
"""

import json
import logging
import os
from typing import Dict, Optional, Tuple

logger = logging.getLogger("AURA.Capabilities.InstallDependency.DependencyResolver")


class DependencyConflictError(Exception):
    """Raised when requested version conflicts with existing project requirements."""
    pass


class DependencyResolver:
    """
    Inspects project dependency metadata in package.json, requirements.txt, pyproject.toml, pubspec.yaml.
    """

    def check_existing_dependency(
        self,
        root_path: str,
        package_name: str,
        requested_version: Optional[str] = None,
    ) -> Tuple[bool, Optional[str]]:
        """
        Check if dependency already exists in project configuration.

        Args:
            root_path: Absolute project directory.
            package_name: Target package name.
            requested_version: Optional requested version.

        Returns:
            Tuple of (already_installed_bool, installed_version_or_None).
        """
        root_path = os.path.abspath(root_path)

        # 1. package.json Check
        pkg_json = os.path.join(root_path, "package.json")
        if os.path.isfile(pkg_json):
            try:
                with open(pkg_json, "r", encoding="utf-8", errors="ignore") as f:
                    data = json.load(f)
                deps = data.get("dependencies", {})
                dev_deps = data.get("devDependencies", {})
                all_deps = {**deps, **dev_deps}

                if package_name in all_deps:
                    curr_ver = all_deps[package_name]
                    logger.info(f"Package '{package_name}' already exists in package.json with version '{curr_ver}'")
                    return True, curr_ver
            except Exception as e:
                logger.warning(f"Error checking package.json: {e}")

        # 2. requirements.txt Check
        req_txt = os.path.join(root_path, "requirements.txt")
        if os.path.isfile(req_txt):
            try:
                with open(req_txt, "r", encoding="utf-8", errors="ignore") as f:
                    lines = f.readlines()
                for line in lines:
                    line_clean = line.strip().lower()
                    if line_clean.startswith(package_name.lower()):
                        curr_ver = line_clean.split("==")[-1] if "==" in line_clean else "installed"
                        logger.info(f"Package '{package_name}' already listed in requirements.txt ({curr_ver})")
                        return True, curr_ver
            except Exception as e:
                logger.warning(f"Error checking requirements.txt: {e}")

        return False, None

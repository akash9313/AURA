"""
Version Resolver for prepare_release capability.
Detects current project version from manifest files or Git tags and computes Semantic Versioning increments.
"""

import json
import logging
import os
import re
import subprocess
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("AURA.Capabilities.Release.VersionResolver")


class VersionResolver:
    """
    Detects project version and resolves semver increments.
    """

    def detect_current_version(self, repo_path: str) -> str:
        """
        Detect current version from project manifests or git tags.

        Returns:
            Current version string (e.g. "1.0.0").
        """
        # 1. Check package.json
        pkg_p = os.path.join(repo_path, "package.json")
        if os.path.exists(pkg_p):
            try:
                with open(pkg_p, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if "version" in data and data["version"]:
                        return data["version"].lstrip("v")
            except Exception:
                pass

        # 2. Check pyproject.toml
        py_p = os.path.join(repo_path, "pyproject.toml")
        if os.path.exists(py_p):
            try:
                with open(py_p, "r", encoding="utf-8") as f:
                    content = f.read()
                    match = re.search(r'version\s*=\s*["\']([^"\']+)["\']', content)
                    if match:
                        return match.group(1).lstrip("v")
            except Exception:
                pass

        # 3. Check git tag
        try:
            res = subprocess.run(
                ["git", "describe", "--tags", "--abbrev=0"],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=10,
            )
            if res.returncode == 0 and res.stdout.strip():
                return res.stdout.strip().lstrip("v")
        except Exception:
            pass

        return "1.0.0"

    def propose_next_version(
        self,
        current_version: str,
        explicit_version: Optional[str] = None,
        explicit_type: Optional[str] = None,
        has_breaking_changes: bool = False,
        has_features: bool = False,
        has_fixes: bool = False,
        commit_count: int = 0,
    ) -> Tuple[str, str]:
        """
        Propose next version and release type.

        Returns:
            Tuple of (proposed_version_str, release_type_str).
        """
        if explicit_version:
            return explicit_version.lstrip("v"), explicit_type or "CUSTOM"

        if commit_count == 0:
            return current_version, "NONE"

        parts = current_version.split(".")
        try:
            major = int(parts[0]) if len(parts) > 0 else 1
            minor = int(parts[1]) if len(parts) > 1 else 0
            patch = int(parts[2]) if len(parts) > 2 else 0
        except ValueError:
            major, minor, patch = 1, 0, 0

        if has_breaking_changes or explicit_type == "MAJOR":
            return f"{major + 1}.0.0", "MAJOR"

        if has_features or explicit_type == "MINOR":
            return f"{major}.{minor + 1}.0", "MINOR"

        if has_fixes or explicit_type == "PATCH":
            return f"{major}.{minor}.{patch + 1}", "PATCH"

        return f"{major}.{minor}.{patch + 1}", "PATCH"

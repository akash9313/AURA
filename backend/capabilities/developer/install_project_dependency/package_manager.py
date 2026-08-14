"""
Package Manager Detector for install_project_dependency capability.
Detects project package manager based on lockfile priority without silently switching managers.
"""

import logging
import os
from typing import Optional, Tuple

from capabilities.developer.open_existing_project.project_detector import ProjectDetector

logger = logging.getLogger("AURA.Capabilities.InstallDependency.PackageManager")


class PackageManagerDetector:
    """
    Detects package manager from primary lockfile signatures.
    """

    def __init__(self):
        self.detector = ProjectDetector()

    def detect_package_manager(
        self,
        root_path: str,
        preferred: Optional[str] = None,
    ) -> Tuple[str, Optional[str]]:
        """
        Detect package manager and primary lockfile.

        Args:
            root_path: Absolute project root directory.
            preferred: Explicit requested package manager override.

        Returns:
            Tuple of (package_manager_string, lockfile_name_or_None).
        """
        root_path = os.path.abspath(root_path)

        if preferred and preferred.strip():
            logger.info(f"Using explicitly requested package manager '{preferred}' for '{root_path}'")
            return preferred.lower().strip(), None

        # Lockfile Signatures
        lockfile_map = [
            ("pnpm-lock.yaml", "pnpm"),
            ("yarn.lock", "yarn"),
            ("package-lock.json", "npm"),
            ("bun.lock", "bun"),
            ("bun.lockb", "bun"),
            ("poetry.lock", "poetry"),
            ("uv.lock", "uv"),
            ("Pipfile.lock", "pipenv"),
            ("pubspec.yaml", "flutter"),
            ("pom.xml", "maven"),
            ("build.gradle", "gradle"),
        ]

        for lock_file, pkg_mgr in lockfile_map:
            if os.path.isfile(os.path.join(root_path, lock_file)):
                logger.info(f"Detected lockfile '{lock_file}' -> package manager '{pkg_mgr}' in '{root_path}'")
                return pkg_mgr, lock_file

        # Stack Fallback
        meta = self.detector.detect_project(root_path)
        if meta.project_type in ("javascript", "typescript", "react", "nextjs", "vite", "vue", "angular"):
            return "npm", "package.json"
        elif meta.project_type == "python":
            return "pip", "requirements.txt"
        elif meta.project_type in ("flutter", "dart"):
            return "flutter", "pubspec.yaml"
        elif meta.project_type == "java":
            return "maven", "pom.xml"

        return "npm", None

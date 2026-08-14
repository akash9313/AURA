import logging
import os
from typing import Optional, Tuple

from capabilities.developer.open_existing_project.project_detector import ProjectDetector

logger = logging.getLogger("AURA.Capabilities.InstallDependency.PackageManager")


class PackageManagerDetector:
    def __init__(self):
        self.detector = ProjectDetector()

    def detect_package_manager(
        self,
        root_path: str,
        preferred: Optional[str] = None,
    ) -> Tuple[str, Optional[str]]:
        root_path = os.path.abspath(root_path)

        if preferred and preferred.strip():
            return preferred.lower().strip(), None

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
                return pkg_mgr, lock_file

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

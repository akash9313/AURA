"""
Project Analyzer for audit_project_dependencies capability.
Detects ecosystem, package manager, manifests, and lockfiles.
"""

import logging
import os
from typing import Any, Dict, List, Tuple

logger = logging.getLogger("AURA.Capabilities.AuditDep.ProjectAnalyzer")


class AuditProjectAnalyzer:
    """
    Analyzes project ecosystem and package manager.
    """

    def analyze_project(self, root_path: str) -> Dict[str, Any]:
        """
        Inspect manifests and lockfiles.

        Returns:
            Dictionary containing package_manager, manifests_list, and lockfiles_list.
        """
        root_path = os.path.abspath(root_path)
        info: Dict[str, Any] = {
            "package_manager": "npm",
            "manifests": [],
            "lockfiles": [],
        }

        # Check Node.js
        if os.path.exists(os.path.join(root_path, "package.json")):
            info["manifests"].append("package.json")

            if os.path.exists(os.path.join(root_path, "pnpm-lock.yaml")):
                info["package_manager"] = "pnpm"
                info["lockfiles"].append("pnpm-lock.yaml")
            elif os.path.exists(os.path.join(root_path, "yarn.lock")):
                info["package_manager"] = "yarn"
                info["lockfiles"].append("yarn.lock")
            elif os.path.exists(os.path.join(root_path, "bun.lockb")):
                info["package_manager"] = "bun"
                info["lockfiles"].append("bun.lockb")
            elif os.path.exists(os.path.join(root_path, "package-lock.json")):
                info["package_manager"] = "npm"
                info["lockfiles"].append("package-lock.json")
            else:
                info["package_manager"] = "npm"

        # Check Python
        elif os.path.exists(os.path.join(root_path, "pyproject.toml")) or os.path.exists(os.path.join(root_path, "requirements.txt")):
            info["package_manager"] = "pip"
            if os.path.exists(os.path.join(root_path, "pyproject.toml")):
                info["manifests"].append("pyproject.toml")
                if os.path.exists(os.path.join(root_path, "poetry.lock")):
                    info["package_manager"] = "poetry"
                    info["lockfiles"].append("poetry.lock")
            if os.path.exists(os.path.join(root_path, "requirements.txt")):
                info["manifests"].append("requirements.txt")
            if os.path.exists(os.path.join(root_path, "Pipfile.lock")):
                info["package_manager"] = "pipenv"
                info["lockfiles"].append("Pipfile.lock")

        # Check Flutter / Dart
        elif os.path.exists(os.path.join(root_path, "pubspec.yaml")):
            info["package_manager"] = "pub"
            info["manifests"].append("pubspec.yaml")
            if os.path.exists(os.path.join(root_path, "pubspec.lock")):
                info["lockfiles"].append("pubspec.lock")

        logger.info(f"Audit Project Analysis resolved '{root_path}': pm='{info['package_manager']}', manifests={info['manifests']}")
        return info

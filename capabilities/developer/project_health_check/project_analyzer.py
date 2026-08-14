import json
import logging
import os
from typing import Any, Dict, List, Tuple

logger = logging.getLogger("AURA.Capabilities.HealthCheck.ProjectAnalyzer")


class HealthProjectAnalyzer:
    def analyze_project(self, root_path: str) -> Dict[str, Any]:
        root_path = os.path.abspath(root_path)
        info: Dict[str, Any] = {
            "project_type": "generic",
            "technology_stack": [],
            "package_manager": "npm",
            "entry_points": [],
        }

        pkg_json = os.path.join(root_path, "package.json")
        if os.path.exists(pkg_json):
            info["project_type"] = "nodejs"
            info["technology_stack"].append("JavaScript")
            try:
                with open(pkg_json, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
                    if "next" in deps:
                        info["technology_stack"].append("Next.js")
                    elif "react" in deps:
                        info["technology_stack"].append("React")
                    if "typescript" in deps or os.path.exists(os.path.join(root_path, "tsconfig.json")):
                        info["technology_stack"].append("TypeScript")
                    if "express" in deps:
                        info["technology_stack"].append("Express")
            except Exception:
                pass

        elif os.path.exists(os.path.join(root_path, "requirements.txt")) or os.path.exists(os.path.join(root_path, "pyproject.toml")) or any(f.endswith(".py") for f in os.listdir(root_path)):
            info["project_type"] = "python"
            info["technology_stack"].append("Python")
            info["package_manager"] = "pip"
            if os.path.exists(os.path.join(root_path, "main.py")):
                info["entry_points"].append("main.py")

        elif os.path.exists(os.path.join(root_path, "pubspec.yaml")):
            info["project_type"] = "flutter"
            info["technology_stack"].extend(["Flutter", "Dart"])
            info["package_manager"] = "flutter"

        return info

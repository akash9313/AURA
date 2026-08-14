import json
import logging
import os
from typing import Any, Dict, Optional

logger = logging.getLogger("AURA.Capabilities.GenerateCode.ArchitectureAnalyzer")


class ArchitectureAnalyzer:
    def analyze_architecture(self, root_path: str) -> Dict[str, Any]:
        root_path = os.path.abspath(root_path)
        arch: Dict[str, Any] = {
            "language": "python",
            "framework": "generic",
            "type_system": "python",
            "extension": ".py",
            "package_manager": "pip",
            "has_tests": False,
        }

        pkg_json = os.path.join(root_path, "package.json")
        if os.path.exists(pkg_json):
            arch["language"] = "javascript"
            arch["type_system"] = "javascript"
            arch["extension"] = ".js"
            arch["package_manager"] = "npm"

            if os.path.exists(os.path.join(root_path, "tsconfig.json")):
                arch["language"] = "typescript"
                arch["type_system"] = "typescript"
                arch["extension"] = ".ts"

            try:
                with open(pkg_json, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}

                    if "next" in deps:
                        arch["framework"] = "nextjs"
                        arch["extension"] = ".tsx" if arch["language"] == "typescript" else ".jsx"
                    elif "react" in deps:
                        arch["framework"] = "react"
                        arch["extension"] = ".tsx" if arch["language"] == "typescript" else ".jsx"
                    elif "express" in deps or "fastify" in deps:
                        arch["framework"] = "express"

                    if "jest" in deps or "vitest" in deps or "mocha" in deps:
                        arch["has_tests"] = True
            except Exception:
                pass

        elif os.path.exists(os.path.join(root_path, "requirements.txt")) or os.path.exists(os.path.join(root_path, "pyproject.toml")) or os.path.exists(os.path.join(root_path, "main.py")):
            arch["language"] = "python"
            arch["type_system"] = "python"
            arch["extension"] = ".py"

            if os.path.exists(os.path.join(root_path, "requirements.txt")):
                try:
                    with open(os.path.join(root_path, "requirements.txt"), "r") as f:
                        text = f.read().lower()
                        if "fastapi" in text:
                            arch["framework"] = "fastapi"
                        elif "flask" in text:
                            arch["framework"] = "flask"
                        elif "django" in text:
                            arch["framework"] = "django"
                except Exception:
                    pass

            if os.path.exists(os.path.join(root_path, "tests")) or os.path.exists(os.path.join(root_path, "test")):
                arch["has_tests"] = True

        elif os.path.exists(os.path.join(root_path, "pubspec.yaml")):
            arch["language"] = "dart"
            arch["framework"] = "flutter"
            arch["type_system"] = "dart"
            arch["extension"] = ".dart"
            arch["package_manager"] = "flutter"

        return arch

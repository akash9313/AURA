"""
Test Discovery for run_project_tests capability.
Discovers configured test framework, manifest scripts, and test file locations across ecosystems.
"""

import json
import logging
import os
from typing import Any, Dict, List, Tuple

logger = logging.getLogger("AURA.Capabilities.RunTests.TestDiscovery")


class TestDiscovery:
    """
    Discovers project test configuration and files.
    """

    def discover_test_setup(self, root_path: str) -> Dict[str, Any]:
        """
        Inspect project manifests and test directories.

        Returns:
            Dictionary containing framework, test_framework, test_script, and test_files.
        """
        root_path = os.path.abspath(root_path)
        setup: Dict[str, Any] = {
            "framework": "generic",
            "test_framework": "unittest",
            "package_manager": "npm",
            "test_script": None,
            "test_files": [],
        }

        # 1. Node.js / JS / TS (package.json)
        pkg_json = os.path.join(root_path, "package.json")
        if os.path.exists(pkg_json):
            setup["framework"] = "nodejs"
            setup["package_manager"] = "npm"
            try:
                with open(pkg_json, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    scripts = data.get("scripts", {})
                    deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}

                    if "test" in scripts:
                        setup["test_script"] = scripts["test"]

                    if "vitest" in deps or "vitest.config.js" in os.listdir(root_path):
                        setup["test_framework"] = "vitest"
                    elif "jest" in deps or "jest.config.js" in os.listdir(root_path):
                        setup["test_framework"] = "jest"
                    elif "mocha" in deps:
                        setup["test_framework"] = "mocha"
                    else:
                        setup["test_framework"] = "npm_test"
            except Exception as e:
                logger.warning(f"Failed to parse package.json for test discovery: {e}")

        # 2. Python (pytest, unittest)
        elif os.path.exists(os.path.join(root_path, "requirements.txt")) or os.path.exists(os.path.join(root_path, "pyproject.toml")) or os.path.exists(os.path.join(root_path, "pytest.ini")) or any(f.endswith(".py") for f in os.listdir(root_path)):
            setup["framework"] = "python"
            setup["package_manager"] = "pip"

            if os.path.exists(os.path.join(root_path, "pytest.ini")) or os.path.exists(os.path.join(root_path, "pyproject.toml")):
                setup["test_framework"] = "pytest"
            else:
                setup["test_framework"] = "unittest"

        # 3. Flutter / Dart
        elif os.path.exists(os.path.join(root_path, "pubspec.yaml")):
            setup["framework"] = "flutter"
            setup["test_framework"] = "flutter_test"
            setup["package_manager"] = "flutter"

        # 4. Java (Maven / Gradle)
        elif os.path.exists(os.path.join(root_path, "pom.xml")):
            setup["framework"] = "java"
            setup["test_framework"] = "junit"
            setup["package_manager"] = "maven"
        elif os.path.exists(os.path.join(root_path, "build.gradle")) or os.path.exists(os.path.join(root_path, "build.gradle.kts")):
            setup["framework"] = "java"
            setup["test_framework"] = "gradle_test"
            setup["package_manager"] = "gradle"

        # Discover test files inside repository
        setup["test_files"] = self._find_test_files(root_path)

        logger.info(f"Discovered test setup for '{root_path}': {setup['framework']}/{setup['test_framework']} ({len(setup['test_files'])} test files)")
        return setup

    def _find_test_files(self, root_path: str) -> List[str]:
        test_files: List[str] = []
        ignore_dirs = {"node_modules", ".git", ".venv", "venv", "__pycache__", "build", "dist", ".next"}

        for root, dirs, files in os.walk(root_path):
            dirs[:] = [d for d in dirs if d not in ignore_dirs]
            for f in files:
                f_lower = f.lower()
                if (f_lower.startswith("test_") or f_lower.endswith("_test.py") or
                    f_lower.endswith(".test.js") or f_lower.endswith(".test.ts") or
                    f_lower.endswith(".spec.js") or f_lower.endswith(".spec.ts") or
                    f_lower.endswith("_test.dart") or f_lower.endswith("Test.java")):
                    rel_p = os.path.relpath(os.path.join(root, f), root_path).replace("\\", "/")
                    test_files.append(rel_p)

        return test_files

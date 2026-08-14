"""
Technology Detector for generate_project_readme capability.
Performs targeted inspection of project manifests to detect languages, frameworks, package managers, and dependencies cleanly.
"""

import json
import logging
import os
from typing import Dict, List, Set, Tuple

logger = logging.getLogger("AURA.Capabilities.GenerateReadme.TechDetector")


class TechnologyDetector:
    """
    Detects project technologies based strictly on repository manifest evidence.
    """

    def detect_technologies(self, root_path: str) -> Tuple[List[str], List[str], Dict[str, Any]]:
        """
        Inspect project manifests and detect supported technologies.

        Returns:
            Tuple of (detected_tech_list, analyzed_manifest_files_list, manifest_metadata_dict).
        """
        root_path = os.path.abspath(root_path)
        technologies: Set[str] = set()
        analyzed_files: List[str] = []
        metadata: Dict[str, Any] = {"scripts": {}, "package_manager": "npm", "dependencies": []}

        # 1. Inspect package.json (Node.js, React, Next.js, Vite, Vue, Angular, TS)
        pkg_json = os.path.join(root_path, "package.json")
        if os.path.exists(pkg_json):
            analyzed_files.append("package.json")
            try:
                with open(pkg_json, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    metadata["scripts"] = data.get("scripts", {})
                    metadata["name"] = data.get("name", os.path.basename(root_path))
                    metadata["description"] = data.get("description", "")

                    deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
                    metadata["dependencies"] = list(deps.keys())

                    technologies.add("JavaScript")
                    if "typescript" in deps or os.path.exists(os.path.join(root_path, "tsconfig.json")):
                        technologies.add("TypeScript")

                    if "next" in deps:
                        technologies.add("Next.js")
                        technologies.add("React")
                    elif "react" in deps:
                        technologies.add("React")

                    if "vite" in deps:
                        technologies.add("Vite")

                    if "vue" in deps:
                        technologies.add("Vue.js")

                    if "@angular/core" in deps:
                        technologies.add("Angular")

                    if "express" in deps or "fastify" in deps or "nest" in deps:
                        technologies.add("Node.js")
            except Exception as e:
                logger.warning(f"Error parsing package.json: {e}")

        # 2. Lockfile Package Manager Detection
        if os.path.exists(os.path.join(root_path, "pnpm-lock.yaml")):
            metadata["package_manager"] = "pnpm"
        elif os.path.exists(os.path.join(root_path, "yarn.lock")):
            metadata["package_manager"] = "yarn"
        elif os.path.exists(os.path.join(root_path, "bun.lockb")) or os.path.exists(os.path.join(root_path, "bun.lock")):
            metadata["package_manager"] = "bun"

        # 3. Python manifests
        req_txt = os.path.join(root_path, "requirements.txt")
        pyp_toml = os.path.join(root_path, "pyproject.toml")
        if os.path.exists(req_txt) or os.path.exists(pyp_toml) or os.path.exists(os.path.join(root_path, "main.py")):
            technologies.add("Python")
            if os.path.exists(req_txt):
                analyzed_files.append("requirements.txt")
            if os.path.exists(pyp_toml):
                analyzed_files.append("pyproject.toml")

        # 4. Flutter/Dart manifest
        pubspec = os.path.join(root_path, "pubspec.yaml")
        if os.path.exists(pubspec):
            analyzed_files.append("pubspec.yaml")
            technologies.add("Flutter")
            technologies.add("Dart")

        # 5. Java manifests
        if os.path.exists(os.path.join(root_path, "pom.xml")):
            analyzed_files.append("pom.xml")
            technologies.add("Java")
            technologies.add("Maven")
        elif os.path.exists(os.path.join(root_path, "build.gradle")) or os.path.exists(os.path.join(root_path, "build.gradle.kts")):
            analyzed_files.append("build.gradle")
            technologies.add("Java")
            technologies.add("Gradle")

        # 6. Docker manifests
        if os.path.exists(os.path.join(root_path, "Dockerfile")):
            analyzed_files.append("Dockerfile")
            technologies.add("Docker")
        if os.path.exists(os.path.join(root_path, "docker-compose.yml")) or os.path.exists(os.path.join(root_path, "docker-compose.yaml")):
            analyzed_files.append("docker-compose.yml")
            technologies.add("Docker Compose")

        tech_list = sorted(list(technologies))
        logger.info(f"Detected technologies for '{root_path}': {tech_list}")
        return tech_list, analyzed_files, metadata

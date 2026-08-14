import json
import logging
import os
import time
from typing import List, Optional

from capabilities.developer.open_existing_project.models import ProjectMetadata

logger = logging.getLogger("AURA.Capabilities.OpenProject.ProjectDetector")


class ProjectDetector:
    def detect_project(self, root_path: str) -> ProjectMetadata:
        root_path = os.path.abspath(root_path)
        project_name = os.path.basename(root_path) or "Project"
        last_mod = os.path.getmtime(root_path) if os.path.exists(root_path) else time.time()

        git_repo = os.path.isdir(os.path.join(root_path, ".git"))
        git_path = os.path.join(root_path, ".git") if git_repo else None

        config_files: List[str] = []
        for filename in [
            "package.json", "next.config.js", "next.config.mjs", "next.config.ts",
            "pyproject.toml", "requirements.txt", "Pipfile", "pom.xml", "build.gradle",
            "CMakeLists.txt", "Makefile", "pubspec.yaml", "Cargo.toml"
        ]:
            if os.path.isfile(os.path.join(root_path, filename)):
                config_files.append(filename)

        project_type = "generic"
        package_manager = None
        primary_language = "unknown"
        framework = None

        if "package.json" in config_files:
            pkg_json_path = os.path.join(root_path, "package.json")
            try:
                with open(pkg_json_path, "r", encoding="utf-8", errors="ignore") as f:
                    pkg_data = json.load(f)

                if "name" in pkg_data and pkg_data["name"]:
                    project_name = pkg_data["name"]

                deps = {**pkg_data.get("dependencies", {}), **pkg_data.get("devDependencies", {})}

                if any(k.startswith("next.config") for k in config_files) or "next" in deps:
                    project_type = "nextjs"
                    framework = "Next.js"
                    primary_language = "typescript" if any(f.endswith(".ts") or f.endswith(".tsx") for f in os.listdir(root_path) if os.path.isfile(os.path.join(root_path, f))) else "javascript"
                elif "react" in deps:
                    project_type = "react"
                    framework = "React"
                    primary_language = "typescript" if "typescript" in deps else "javascript"
                else:
                    project_type = "javascript"
                    primary_language = "typescript" if "typescript" in deps else "javascript"

                if os.path.isfile(os.path.join(root_path, "pnpm-lock.yaml")):
                    package_manager = "pnpm"
                elif os.path.isfile(os.path.join(root_path, "yarn.lock")):
                    package_manager = "yarn"
                else:
                    package_manager = "npm"

            except Exception as e:
                logger.warning(f"Error reading package.json at '{root_path}': {e}")

        elif "pubspec.yaml" in config_files:
            try:
                with open(os.path.join(root_path, "pubspec.yaml"), "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()

                if "flutter:" in content or "sdk: flutter" in content:
                    project_type = "flutter"
                    framework = "Flutter"
                    primary_language = "dart"
                else:
                    project_type = "dart"
                    primary_language = "dart"
                package_manager = "pub"
            except Exception as e:
                logger.warning(f"Error reading pubspec.yaml at '{root_path}': {e}")

        elif any(k in config_files for k in ("pyproject.toml", "requirements.txt", "Pipfile")):
            project_type = "python"
            primary_language = "python"
            if "pyproject.toml" in config_files:
                package_manager = "poetry"
            elif "Pipfile" in config_files:
                package_manager = "pipenv"
            else:
                package_manager = "pip"

        elif any(k in config_files for k in ("pom.xml", "build.gradle")):
            project_type = "java"
            primary_language = "java"
            package_manager = "maven" if "pom.xml" in config_files else "gradle"

        elif any(k in config_files for k in ("CMakeLists.txt", "Makefile")):
            project_type = "cpp"
            primary_language = "cpp"
            package_manager = "cmake" if "CMakeLists.txt" in config_files else "make"

        elif git_repo:
            project_type = "generic"
            primary_language = "unknown"

        return ProjectMetadata(
            project_name=project_name,
            root_path=root_path,
            project_type=project_type,
            git_repository=git_repo,
            git_path=git_path,
            package_manager=package_manager,
            primary_language=primary_language,
            framework=framework,
            config_files=config_files,
            last_modified=last_mod,
        )

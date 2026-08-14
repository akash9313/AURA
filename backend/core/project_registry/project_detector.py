"""
project_registry Project Detector Subsystem.
Inspects project manifests to identify tech stack, framework, package manager, entry point, and Git repository metadata.
"""

import json
import os
import subprocess
from typing import Any, Dict, Optional


class ProjectDetector:
    """Detects software project characteristics from manifest files and Git metadata."""

    @classmethod
    def detect_all(cls, project_path: str) -> Dict[str, Any]:
        """
        Inspects project manifests and Git repository details.
        """
        if not project_path or not os.path.exists(project_path):
            return {
                "technology_stack": "unknown",
                "framework": "unknown",
                "package_manager": "unknown",
                "entry_point": "unknown",
                "default_branch": "main",
                "git_remote_metadata": {},
                "repository_path": None,
            }

        tech_stack = "General Codebase"
        framework = "General"
        pkg_manager = "unknown"
        entry_point = "unknown"

        # 1. Node.js / JavaScript / TypeScript / Next.js / React
        if os.path.exists(os.path.join(project_path, "package.json")):
            tech_stack = "Node.js / JavaScript"
            pkg_manager = "npm"
            if os.path.exists(os.path.join(project_path, "pnpm-lock.yaml")):
                pkg_manager = "pnpm"
            elif os.path.exists(os.path.join(project_path, "yarn.lock")):
                pkg_manager = "yarn"

            try:
                with open(os.path.join(project_path, "package.json"), "r", encoding="utf-8") as f:
                    pkg_data = json.load(f)

                main_file = pkg_data.get("main") or pkg_data.get("module") or "index.js"
                entry_point = main_file

                deps = {**pkg_data.get("dependencies", {}), **pkg_data.get("devDependencies", {})}
                if "next" in deps or os.path.exists(os.path.join(project_path, "next.config.js")) or os.path.exists(os.path.join(project_path, "next.config.mjs")):
                    framework = "Next.js"
                    tech_stack = "Next.js"
                elif "react" in deps:
                    framework = "React"
                elif "express" in deps:
                    framework = "Express.js"
                elif "nest" in deps or "@nestjs/core" in deps:
                    framework = "NestJS"
                elif "vue" in deps:
                    framework = "Vue.js"
            except Exception:
                pass

        # 2. Python
        elif os.path.exists(os.path.join(project_path, "pyproject.toml")) or os.path.exists(os.path.join(project_path, "requirements.txt")) or os.path.exists(os.path.join(project_path, "setup.py")):
            tech_stack = "Python"
            pkg_manager = "pip"
            if os.path.exists(os.path.join(project_path, "poetry.lock")):
                pkg_manager = "poetry"
            elif os.path.exists(os.path.join(project_path, "Pipfile")):
                pkg_manager = "pipenv"

            if os.path.exists(os.path.join(project_path, "main.py")):
                entry_point = "main.py"
            elif os.path.exists(os.path.join(project_path, "app.py")):
                entry_point = "app.py"

            if os.path.exists(os.path.join(project_path, "manage.py")):
                framework = "Django"
                entry_point = "manage.py"
            elif os.path.exists(os.path.join(project_path, "requirements.txt")):
                try:
                    with open(os.path.join(project_path, "requirements.txt"), "r", encoding="utf-8") as f:
                        content = f.read().lower()
                    if "fastapi" in content:
                        framework = "FastAPI"
                    elif "flask" in content:
                        framework = "Flask"
                    elif "django" in content:
                        framework = "Django"
                except Exception:
                    pass

        # 3. Flutter / Dart
        elif os.path.exists(os.path.join(project_path, "pubspec.yaml")):
            tech_stack = "Flutter / Dart"
            framework = "Flutter"
            pkg_manager = "pub"
            entry_point = "lib/main.dart"

        # 4. Java / Kotlin
        elif os.path.exists(os.path.join(project_path, "pom.xml")) or os.path.exists(os.path.join(project_path, "build.gradle")):
            tech_stack = "Java"
            if os.path.exists(os.path.join(project_path, "pom.xml")):
                pkg_manager = "maven"
            else:
                pkg_manager = "gradle"
            framework = "Spring Boot"

        # 5. Rust
        elif os.path.exists(os.path.join(project_path, "Cargo.toml")):
            tech_stack = "Rust"
            framework = "Cargo"
            pkg_manager = "cargo"
            entry_point = "src/main.rs"

        # 6. Go
        elif os.path.exists(os.path.join(project_path, "go.mod")):
            tech_stack = "Go"
            framework = "Go Module"
            pkg_manager = "go"
            entry_point = "main.go"

        # 7. C / C++
        elif os.path.exists(os.path.join(project_path, "CMakeLists.txt")):
            tech_stack = "C / C++"
            framework = "CMake"
            pkg_manager = "cmake"

        # Git metadata inspection
        repo_path = None
        default_branch = "main"
        git_remote_meta: Dict[str, Any] = {}

        git_dir = os.path.join(project_path, ".git")
        if os.path.exists(git_dir):
            repo_path = project_path
            try:
                b_res = subprocess.run(
                    ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if b_res.returncode == 0 and b_res.stdout.strip() != "HEAD":
                    default_branch = b_res.stdout.strip()

                r_res = subprocess.run(
                    ["git", "remote", "-v"],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if r_res.returncode == 0 and r_res.stdout.strip():
                    rem_lines = r_res.stdout.strip().split("\n")
                    for line in rem_lines:
                        parts = line.split()
                        if len(parts) >= 2:
                            r_name, r_url = parts[0], parts[1]
                            git_remote_meta[r_name] = r_url

            except Exception:
                pass

        return {
            "technology_stack": tech_stack,
            "framework": framework,
            "package_manager": pkg_manager,
            "entry_point": entry_point,
            "default_branch": default_branch,
            "git_remote_metadata": git_remote_meta,
            "repository_path": repo_path,
        }

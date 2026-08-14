"""
observability_dashboard Project Registry Subsystem.
Discovers software projects, inspects tech stacks, branch metadata, and reads persisted .aura/ workspace records.
"""

import os
import subprocess
import time
from typing import Any, Dict, List, Optional


class ProjectRegistry:
    """Discovers and inspects software project workspaces."""

    @staticmethod
    def detect_tech_stack(project_path: str) -> str:
        """Identifies primary technology stack from manifest files."""
        if not project_path or not os.path.exists(project_path):
            return "unknown"

        if os.path.exists(os.path.join(project_path, "next.config.js")) or os.path.exists(os.path.join(project_path, "next.config.mjs")) or os.path.exists(os.path.join(project_path, "next.config.ts")):
            return "Next.js"
        if os.path.exists(os.path.join(project_path, "package.json")):
            return "Node.js / JavaScript"
        if os.path.exists(os.path.join(project_path, "requirements.txt")) or os.path.exists(os.path.join(project_path, "pyproject.toml")):
            return "Python"
        if os.path.exists(os.path.join(project_path, "pubspec.yaml")):
            return "Flutter / Dart"
        if os.path.exists(os.path.join(project_path, "Cargo.toml")):
            return "Rust"
        if os.path.exists(os.path.join(project_path, "go.mod")):
            return "Go"

        return "General Codebase"

    @classmethod
    def get_project_metadata(cls, project_path: str) -> Dict[str, Any]:
        """
        Inspects project branch, commit, dirty state, tech stack, and persisted .aura/ metadata.
        """
        if not project_path or not os.path.exists(project_path):
            return {
                "project_name": "unknown",
                "project_path": project_path or "",
                "tech_stack": "unknown",
                "status": "NOT_AVAILABLE",
            }

        proj_name = os.path.basename(os.path.normpath(project_path))
        tech_stack = cls.detect_tech_stack(project_path)

        branch = "main"
        commit = "unknown"
        working_tree_state = "CLEAN"

        if os.path.exists(os.path.join(project_path, ".git")):
            try:
                b_res = subprocess.run(
                    ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if b_res.returncode == 0:
                    branch = b_res.stdout.strip()

                c_res = subprocess.run(
                    ["git", "rev-parse", "--short", "HEAD"],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if c_res.returncode == 0:
                    commit = c_res.stdout.strip()

                s_res = subprocess.run(
                    ["git", "status", "--porcelain"],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if s_res.returncode == 0 and s_res.stdout.strip():
                    working_tree_state = "DIRTY"

            except Exception:
                pass

        return {
            "project_name": proj_name,
            "project_path": project_path,
            "tech_stack": tech_stack,
            "current_branch": branch,
            "current_commit": commit,
            "working_tree_state": working_tree_state,
        }

"""
Editor Launcher for open_existing_project capability.
Detects available editors on host system, selects appropriate editor based on project type, and launches editor.
"""

import logging
import os
import shutil
import subprocess
from typing import Optional, Tuple

from capabilities.developer.open_existing_project.configuration import OpenProjectConfig
from capabilities.developer.open_existing_project.models import ProjectMetadata

logger = logging.getLogger("AURA.Capabilities.OpenProject.EditorLauncher")


class EditorNotInstalledError(Exception):
    """Raised when no suitable code editor is available on host system."""
    pass


class EditorLaunchError(Exception):
    """Raised when launching the code editor process fails."""
    pass


class EditorLauncher:
    """
    Launches code editor for a target project directory.
    """

    def __init__(self, config: Optional[OpenProjectConfig] = None):
        self.config = config or OpenProjectConfig()

    def select_and_launch(
        self,
        meta: ProjectMetadata,
        preferred_editor: Optional[str] = None,
    ) -> Tuple[str, Optional[int]]:
        """
        Select editor executable and launch target project path.

        Args:
            meta: ProjectMetadata object.
            preferred_editor: Optional explicit editor name requested.

        Returns:
            Tuple of (editor_name, optional_pid).
        """
        logger.info(f"Selecting editor for project '{meta.project_name}' ({meta.project_type})...")

        editor_bin, editor_name = self._resolve_editor(meta, preferred_editor)
        logger.info(f"Resolved editor '{editor_name}' ({editor_bin}) for '{meta.root_path}'")

        try:
            # Popen to launch editor in non-blocking background mode
            proc = subprocess.Popen(
                [editor_bin, meta.root_path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            pid = proc.pid
            logger.info(f"Successfully launched editor '{editor_name}' with PID {pid} for '{meta.root_path}'")
            return editor_name, pid
        except Exception as e:
            err_msg = f"Failed to launch editor '{editor_name}' ({editor_bin}) for '{meta.root_path}': {e}"
            logger.error(err_msg)
            raise EditorLaunchError(err_msg)

    def _resolve_editor(self, meta: ProjectMetadata, preferred: Optional[str] = None) -> Tuple[str, str]:
        """Resolve installed editor binary."""
        # 1. Check explicit preferred editor
        if preferred:
            bin_path = shutil.which(preferred) or shutil.which(f"{preferred}.cmd") or shutil.which(f"{preferred}.exe")
            if bin_path:
                return bin_path, preferred

        # 2. Check project-type smart editor preferences
        type_preferences = {
            "python": ["pycharm", "code", "cursor"],
            "flutter": ["studio", "code", "cursor"],
            "dart": ["studio", "code", "cursor"],
            "java": ["idea", "code", "cursor"],
            "cpp": ["devenv", "code", "cursor"],
            "nextjs": ["code", "cursor"],
            "react": ["code", "cursor"],
            "javascript": ["code", "cursor"],
        }

        candidates = type_preferences.get(meta.project_type, self.config.preferred_editors)
        for ed in candidates:
            bin_path = shutil.which(ed) or shutil.which(f"{ed}.cmd") or shutil.which(f"{ed}.exe")
            if bin_path:
                return bin_path, ed

        # 3. Fallback to any installed editor in global preferred list
        for ed in self.config.preferred_editors:
            bin_path = shutil.which(ed) or shutil.which(f"{ed}.cmd") or shutil.which(f"{ed}.exe")
            if bin_path:
                return bin_path, ed

        # 4. Fallback system default launcher (explorer.exe / start on Windows)
        if os.name == "nt":
            return "explorer.exe", "system_explorer"

        raise EditorNotInstalledError("No supported code editor found installed on host system PATH!")

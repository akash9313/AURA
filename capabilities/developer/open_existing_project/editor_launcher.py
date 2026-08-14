import logging
import os
import shutil
import subprocess
from typing import Optional, Tuple

from capabilities.developer.open_existing_project.configuration import OpenProjectConfig
from capabilities.developer.open_existing_project.models import ProjectMetadata

logger = logging.getLogger("AURA.Capabilities.OpenProject.EditorLauncher")


class EditorNotInstalledError(Exception):
    pass


class EditorLaunchError(Exception):
    pass


class EditorLauncher:
    def __init__(self, config: Optional[OpenProjectConfig] = None):
        self.config = config or OpenProjectConfig()

    def select_and_launch(
        self,
        meta: ProjectMetadata,
        preferred_editor: Optional[str] = None,
    ) -> Tuple[str, Optional[int]]:
        editor_bin, editor_name = self._resolve_editor(meta, preferred_editor)

        try:
            proc = subprocess.Popen(
                [editor_bin, meta.root_path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            return editor_name, proc.pid
        except Exception as e:
            raise EditorLaunchError(f"Failed to launch editor '{editor_name}': {e}")

    def _resolve_editor(self, meta: ProjectMetadata, preferred: Optional[str] = None) -> Tuple[str, str]:
        if preferred:
            bin_path = shutil.which(preferred) or shutil.which(f"{preferred}.cmd") or shutil.which(f"{preferred}.exe")
            if bin_path:
                return bin_path, preferred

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

        for ed in self.config.preferred_editors:
            bin_path = shutil.which(ed) or shutil.which(f"{ed}.cmd") or shutil.which(f"{ed}.exe")
            if bin_path:
                return bin_path, ed

        if os.name == "nt":
            return "explorer.exe", "system_explorer"

        raise EditorNotInstalledError("No supported code editor found installed on host system PATH!")

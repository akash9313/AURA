"""
File Selector for generate_code_changes capability.
Identifies relevant source files to create or modify based on prompt keywords and project layout.
"""

import logging
import os
import re
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("AURA.Capabilities.GenerateCode.FileSelector")


class FileSelector:
    """
    Selects target files for code generation.
    """

    def select_files(
        self,
        root_path: str,
        prompt: str,
        architecture: Dict[str, Any],
        explicit_target_files: Optional[List[str]] = None,
    ) -> Tuple[List[str], List[str]]:
        """
        Determine (files_to_create, files_to_modify).

        Returns:
            Tuple of (files_to_create_list, files_to_modify_list).
        """
        root_path = os.path.abspath(root_path)

        if explicit_target_files:
            to_create: List[str] = []
            to_modify: List[str] = []
            for tf in explicit_target_files:
                full_p = os.path.join(root_path, tf)
                if os.path.exists(full_p):
                    to_modify.append(tf)
                else:
                    to_create.append(tf)
            return to_create, to_modify

        ext = architecture.get("extension", ".py")
        prompt_lower = prompt.lower()

        # Check keyword intent
        if "health" in prompt_lower or "endpoint" in prompt_lower or "route" in prompt_lower or "api" in prompt_lower:
            if architecture["framework"] in ("fastapi", "flask") or architecture["language"] == "python":
                main_py = os.path.join(root_path, "main.py")
                if os.path.exists(main_py):
                    return [], ["main.py"]
                else:
                    return ["main.py"], []
            elif architecture["framework"] == "express" or architecture["language"] in ("javascript", "typescript"):
                server_js = "server" + ext if os.path.exists(os.path.join(root_path, "server" + ext)) else "index" + ext
                if os.path.exists(os.path.join(root_path, server_js)):
                    return [], [server_js]
                else:
                    return [server_js], []

        elif "login" in prompt_lower or "button" in prompt_lower or "component" in prompt_lower or "dashboard" in prompt_lower:
            name_slug = re.sub(r"[^a-zA-Z0-9_]", "_", prompt_lower.split()[0])
            comp_path = os.path.join("src", "components", f"{name_slug.capitalize()}{ext}")
            return [comp_path], []

        # Default fallback
        default_file = "main" + ext if architecture["language"] == "python" else "index" + ext
        if os.path.exists(os.path.join(root_path, default_file)):
            return [], [default_file]
        return [default_file], []

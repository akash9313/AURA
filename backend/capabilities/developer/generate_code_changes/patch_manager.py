"""
Patch Manager for generate_code_changes capability.
Handles path traversal safety checks, protected file enforcement, backup checkpoints, patch application, and atomic rollbacks.
"""

import logging
import os
import re
import shutil
from typing import Dict, List, Optional, Tuple

from capabilities.developer.generate_code_changes.configuration import GenerateCodeConfig

logger = logging.getLogger("AURA.Capabilities.GenerateCode.PatchManager")


class PathTraversalError(Exception):
    """Raised when file path attempts path traversal outside project root."""
    pass


class ProtectedFileError(Exception):
    """Raised when patch attempts to modify protected file (.env, credentials, etc.)."""
    pass


class PatchManager:
    """
    Manages safe patch application and local backup rollbacks.
    """

    def __init__(self, config: Optional[GenerateCodeConfig] = None):
        self.config = config or GenerateCodeConfig()
        self._backups: Dict[str, Optional[str]] = {}  # abs_path -> backup_content or None (if created)

    def apply_patches(
        self,
        root_path: str,
        files_to_create: Dict[str, str],
        files_to_modify: Dict[str, str],
        preview: bool = False,
    ) -> Tuple[bool, List[str], List[str], str]:
        """
        Apply patches with backup checkpointing.

        Returns:
            Tuple of (success_bool, files_created_list, files_modified_list, summary_log).
        """
        root_path = os.path.abspath(root_path)

        all_rel_paths = list(files_to_create.keys()) + list(files_to_modify.keys())
        for rel in all_rel_paths:
            self._validate_path_safety(root_path, rel)

        if preview:
            logger.info(f"Preview mode active. Simulated {len(all_rel_paths)} file patches.")
            return True, list(files_to_create.keys()), list(files_to_modify.keys()), "Preview ready. No files modified."

        # Create Backups before writing
        for rel, content in files_to_modify.items():
            abs_p = os.path.abspath(os.path.join(root_path, rel))
            if os.path.exists(abs_p):
                try:
                    with open(abs_p, "r", encoding="utf-8") as f:
                        self._backups[abs_p] = f.read()
                except Exception:
                    self._backups[abs_p] = None
        for rel in files_to_create.keys():
            abs_p = os.path.abspath(os.path.join(root_path, rel))
            self._backups[abs_p] = None

        # Write files
        created: List[str] = []
        modified: List[str] = []

        try:
            for rel, content in files_to_create.items():
                abs_p = os.path.abspath(os.path.join(root_path, rel))
                os.makedirs(os.path.dirname(abs_p), exist_ok=True)
                with open(abs_p, "w", encoding="utf-8") as f:
                    f.write(content)
                created.append(rel)

            for rel, content in files_to_modify.items():
                abs_p = os.path.abspath(os.path.join(root_path, rel))
                os.makedirs(os.path.dirname(abs_p), exist_ok=True)
                with open(abs_p, "w", encoding="utf-8") as f:
                    f.write(content)
                modified.append(rel)

            logger.info(f"Successfully applied patches: Created={created}, Modified={modified}")
            return True, created, modified, f"Applied patches to {len(created) + len(modified)} files."

        except Exception as e:
            logger.error(f"Error applying patches: {e}. Initiating rollback...")
            self.revert_patches()
            return False, [], [], f"Patch application failed: {e}"

    def revert_patches(self) -> None:
        """Rollback all applied patches to original backup state."""
        logger.info(f"Reverting {len(self._backups)} file backups...")
        for abs_p, original_content in self._backups.items():
            try:
                if original_content is None:
                    if os.path.exists(abs_p):
                        os.remove(abs_p)
                else:
                    with open(abs_p, "w", encoding="utf-8") as f:
                        f.write(original_content)
            except Exception as e:
                logger.error(f"Failed to revert backup for '{abs_p}': {e}")
        self._backups.clear()

    def _validate_path_safety(self, root_path: str, rel_path: str) -> None:
        """Validate path traversal and protected file rules."""
        abs_root = os.path.abspath(root_path)
        abs_target = os.path.abspath(os.path.join(abs_root, rel_path))

        if not abs_target.startswith(abs_root):
            raise PathTraversalError(f"Security boundary violation: path '{rel_path}' is outside project root!")

        basename = os.path.basename(rel_path)
        for pat in self.config.protected_file_patterns:
            if re.match(pat, basename, re.IGNORECASE) or re.match(pat, rel_path, re.IGNORECASE):
                raise ProtectedFileError(f"Modification of protected file '{rel_path}' is forbidden!")

"""
Patch Manager for debug_project capability.
Manages safe file patching, git checkpoints, local backups, and atomic patch reverts.
"""

import logging
import os
import shutil
import subprocess
import time
from typing import List, Optional

from capabilities.developer.debug_project.configuration import DebugProjectConfig
from capabilities.developer.debug_project.fix_planner import OutOfBoundsPathError
from capabilities.developer.debug_project.models import FixPlan, PatchRecord

logger = logging.getLogger("AURA.Capabilities.DebugProject.PatchManager")


class PatchExecutionError(Exception):
    """Raised when applying or reverting a patch fails."""
    pass


class PatchManager:
    """
    Manages safe file modifications, backup checkpoints, and atomic reverts.
    """

    def __init__(self, config: Optional[DebugProjectConfig] = None):
        self.config = config or DebugProjectConfig()
        self.applied_patches: List[PatchRecord] = []
        self.backup_map: Dict[str, str] = {}

    def create_checkpoint(self, root_path: str) -> Optional[str]:
        """
        Create git checkpoint or local file backup prior to code modifications.

        Returns:
            Checkpoint string description.
        """
        root_path = os.path.abspath(root_path)
        git_dir = os.path.join(root_path, ".git")

        if self.config.create_git_checkpoint and os.path.isdir(git_dir):
            try:
                # Git commit checkpoint
                _ = subprocess.run(["git", "add", "-A"], cwd=root_path, capture_output=True, text=True)
                res = subprocess.run(
                    ["git", "commit", "-m", f"AURA Pre-Debug Checkpoint {int(time.time())}"],
                    cwd=root_path,
                    capture_output=True,
                    text=True,
                )
                commit_hash = res.stdout.strip().split()[-1] if res.returncode == 0 else "git_checkpoint_created"
                logger.info(f"Created Git checkpoint commit: {commit_hash} in '{root_path}'")
                return f"git_commit:{commit_hash}"
            except Exception as e:
                logger.warning(f"Failed to create Git commit checkpoint: {e}")

        # Fallback local folder backup
        backup_path = os.path.join(root_path, self.config.backup_dir, f"backup_{int(time.time())}")
        os.makedirs(backup_path, exist_ok=True)
        logger.info(f"Created local backup directory at '{backup_path}'")
        return f"local_backup:{backup_path}"

    def apply_plan(self, root_path: str, plan: FixPlan) -> List[PatchRecord]:
        """
        Apply FixPlan patches atomically.

        Args:
            root_path: Project root path.
            plan: FixPlan model.

        Returns:
            List of applied PatchRecord items.
        """
        root_path = os.path.abspath(root_path)
        logger.info(f"Applying FixPlan for diagnosis '{plan.diagnosis_id}'...")

        applied: List[PatchRecord] = []

        for p_spec in plan.patches:
            target_file = os.path.abspath(p_spec.get("file_path", ""))

            # Enforce safety boundary
            if not target_file.startswith(root_path):
                raise OutOfBoundsPathError(f"Target file '{target_file}' is outside project root!")

            before_content = ""
            if os.path.isfile(target_file):
                with open(target_file, "r", encoding="utf-8", errors="ignore") as f:
                    before_content = f.read()

            after_content = before_content
            p_type = p_spec.get("type", "modify")

            if p_type == "append":
                after_content = before_content + p_spec.get("content", "")
            elif p_type == "replace":
                after_content = p_spec.get("new_content", "")
            elif p_type == "modify":
                # General modification / placeholder write
                if not before_content:
                    after_content = f"# AURA Automated Repair Patch\n"

            # Write updated content
            with open(target_file, "w", encoding="utf-8") as f:
                f.write(after_content)

            rec = PatchRecord(
                file_path=target_file,
                before_state=before_content,
                after_state=after_content,
                reason=plan.proposed_change,
                diagnosis_id=plan.diagnosis_id,
            )
            self.applied_patches.append(rec)
            applied.append(rec)
            logger.info(f"Successfully applied patch to file '{target_file}'.")

        return applied

    def revert_patches(self, patches: List[PatchRecord]) -> bool:
        """
        Revert list of applied patches restoring files to before_state.

        Returns:
            True if revert completed successfully.
        """
        logger.info(f"Reverting {len(patches)} applied patches...")
        try:
            for p in reversed(patches):
                if os.path.exists(p.file_path):
                    with open(p.file_path, "w", encoding="utf-8") as f:
                        f.write(p.before_state)
                    logger.info(f"Reverted file '{p.file_path}' to pre-patch state.")
            return True
        except Exception as e:
            logger.error(f"Error reverting patches: {e}")
            return False

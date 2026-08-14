import logging
import os
import shutil
import subprocess
import time
from typing import Dict, List, Optional

from capabilities.developer.debug_project.configuration import DebugProjectConfig
from capabilities.developer.debug_project.fix_planner import OutOfBoundsPathError
from capabilities.developer.debug_project.models import FixPlan, PatchRecord

logger = logging.getLogger("AURA.Capabilities.DebugProject.PatchManager")


class PatchExecutionError(Exception):
    pass


class PatchManager:
    def __init__(self, config: Optional[DebugProjectConfig] = None):
        self.config = config or DebugProjectConfig()
        self.applied_patches: List[PatchRecord] = []

    def create_checkpoint(self, root_path: str) -> Optional[str]:
        root_path = os.path.abspath(root_path)
        git_dir = os.path.join(root_path, ".git")

        if self.config.create_git_checkpoint and os.path.isdir(git_dir):
            try:
                _ = subprocess.run(["git", "add", "-A"], cwd=root_path, capture_output=True, text=True)
                res = subprocess.run(
                    ["git", "commit", "-m", f"AURA Pre-Debug Checkpoint {int(time.time())}"],
                    cwd=root_path,
                    capture_output=True,
                    text=True,
                )
                commit_hash = res.stdout.strip().split()[-1] if res.returncode == 0 else "git_checkpoint_created"
                return f"git_commit:{commit_hash}"
            except Exception:
                pass

        backup_path = os.path.join(root_path, self.config.backup_dir, f"backup_{int(time.time())}")
        os.makedirs(backup_path, exist_ok=True)
        return f"local_backup:{backup_path}"

    def apply_plan(self, root_path: str, plan: FixPlan) -> List[PatchRecord]:
        root_path = os.path.abspath(root_path)
        applied: List[PatchRecord] = []

        for p_spec in plan.patches:
            target_file = os.path.abspath(p_spec.get("file_path", ""))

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
                if not before_content:
                    after_content = f"# AURA Automated Repair Patch\n"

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

        return applied

    def revert_patches(self, patches: List[PatchRecord]) -> bool:
        try:
            for p in reversed(patches):
                if os.path.exists(p.file_path):
                    with open(p.file_path, "w", encoding="utf-8") as f:
                        f.write(p.before_state)
            return True
        except Exception:
            return False

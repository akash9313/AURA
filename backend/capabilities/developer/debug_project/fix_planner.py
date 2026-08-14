"""
Fix Planner for debug_project capability.
Generates structured FixPlan repairs based on DiagnosticReport findings.
Assesses risk levels and validates file paths stay strictly inside project root.
"""

import logging
import os
from typing import Dict, List, Optional

from capabilities.developer.debug_project.models import DiagnosticReport, FixPlan

logger = logging.getLogger("AURA.Capabilities.DebugProject.FixPlanner")


class OutOfBoundsPathError(Exception):
    """Raised when proposed patch targets a file outside project root boundary."""
    pass


class FixPlanner:
    """
    Generates structured FixPlan models from DiagnosticReport diagnostics.
    """

    def plan_fix(self, root_path: str, diagnostic: DiagnosticReport) -> FixPlan:
        """
        Generate structured FixPlan containing minimal patch operations.

        Args:
            root_path: Absolute project root directory.
            diagnostic: DiagnosticReport model.

        Returns:
            FixPlan object.
        """
        root_path = os.path.abspath(root_path)
        logger.info(f"Planning fix for diagnostic '{diagnostic.error_id}' ({diagnostic.error_type}) in '{root_path}'...")

        patches: List[Dict[str, Any]] = []
        affected_files: List[str] = []
        proposed_change = ""
        expected_result = ""
        verification_method = "reproduce_startup"
        risk_level = "low"

        # 1. Missing Dependency (Python or Node)
        if diagnostic.error_type == "missing_dependency":
            if "no module named" in diagnostic.message.lower():
                mod = diagnostic.message.split("'")[1] if "'" in diagnostic.message else "dependency"
                target = os.path.join(root_path, "requirements.txt")
                self._validate_file_in_root(root_path, target)
                affected_files.append(target)
                proposed_change = f"Append missing Python dependency '{mod}' to requirements.txt"
                expected_result = f"Module '{mod}' resolved during execution"
                patches.append({
                    "type": "append",
                    "file_path": target,
                    "content": f"\n{mod}\n",
                })
            else:
                target = os.path.join(root_path, "package.json")
                self._validate_file_in_root(root_path, target)
                affected_files.append(target)
                proposed_change = f"Add missing package metadata entry to package.json"
                expected_result = "Package metadata updated"

        # 2. Syntax Error or Import Error in Python file
        elif diagnostic.error_type == "syntax_error" and diagnostic.file_path:
            target = self._resolve_target_path(root_path, diagnostic.file_path)
            self._validate_file_in_root(root_path, target)
            affected_files.append(target)
            proposed_change = f"Fix syntax typo in file '{os.path.basename(target)}' at line {diagnostic.line_number or 1}"
            expected_result = "Syntax error resolved and code compiles"
            patches.append({
                "type": "modify",
                "file_path": target,
                "line": diagnostic.line_number or 1,
            })

        # 3. Port Conflict
        elif diagnostic.error_type == "port_conflict":
            target = os.path.join(root_path, "package.json")
            self._validate_file_in_root(root_path, target)
            affected_files.append(target)
            proposed_change = "Auto-switch port or update start script to use next available port"
            expected_result = "Server starts on available alternative port"

        # Fallback Generic
        else:
            proposed_change = f"Apply corrective patch for {diagnostic.message}"
            expected_result = "Original diagnostic error resolved"
            risk_level = "medium"

        plan = FixPlan(
            diagnosis_id=diagnostic.error_id,
            proposed_change=proposed_change,
            affected_files=affected_files,
            expected_result=expected_result,
            verification_method=verification_method,
            risk_level=risk_level,
            patches=patches,
        )

        logger.info(f"FixPlan generated for '{diagnostic.error_id}': '{proposed_change}' (Risk: {risk_level})")
        return plan

    def _resolve_target_path(self, root_path: str, file_path: str) -> str:
        if os.path.isabs(file_path):
            return file_path
        return os.path.abspath(os.path.join(root_path, file_path))

    def _validate_file_in_root(self, root_path: str, target_file: str) -> None:
        """Enforce strict safety boundary: target file MUST be inside root_path."""
        abs_root = os.path.abspath(root_path)
        abs_target = os.path.abspath(target_file)
        if not abs_target.startswith(abs_root):
            raise OutOfBoundsPathError(f"Security boundary violation: target path '{abs_target}' is outside project root '{abs_root}'!")

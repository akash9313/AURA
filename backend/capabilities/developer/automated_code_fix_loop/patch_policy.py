"""
Patch Policy Evaluator for automated_code_fix_loop capability.
Enforces high-confidence, low-risk, localized repair policy guards.
"""

import logging
from typing import Any, Dict, List, Tuple

from capabilities.developer.automated_code_fix_loop.configuration import FixLoopConfig

logger = logging.getLogger("AURA.Capabilities.FixLoop.PatchPolicy")


class PatchPolicy:
    """
    Evaluates proposed fixes against safety policy limits.
    """

    def __init__(self, config: FixLoopConfig = None):
        self.config = config or FixLoopConfig()

    def evaluate_patch_safety(
        self,
        confidence: float,
        affected_files: List[str],
        patch_content: str,
        diagnosis_risk: str = "LOW",
    ) -> Tuple[bool, str]:
        """
        Evaluate patch safety.

        Returns:
            Tuple of (is_safe_bool, reason_str).
        """
        if confidence < self.config.min_confidence_threshold:
            return False, f"Confidence {confidence:.2f} is below minimum threshold {self.config.min_confidence_threshold}."

        if len(affected_files) > self.config.max_files_changed_per_attempt:
            return False, f"Affected files ({len(affected_files)}) exceed maximum allowed per attempt ({self.config.max_files_changed_per_attempt})."

        if len(patch_content.encode("utf-8")) > self.config.max_patch_size_bytes:
            return False, f"Patch size ({len(patch_content)} bytes) exceeds maximum limit ({self.config.max_patch_size_bytes} bytes)."

        sensitive_keywords = {"auth", "security", "password", "token", "migration", "secret"}
        for f in affected_files:
            f_lower = f.lower()
            if any(kw in f_lower for kw in sensitive_keywords):
                return False, f"Patch touches security-sensitive or protected file: '{f}'."

        if diagnosis_risk.upper() in ("HIGH", "CRITICAL"):
            return False, f"Diagnosis risk is '{diagnosis_risk}', requiring manual review."

        return True, "Patch satisfies high-confidence, low-risk, localized policy."

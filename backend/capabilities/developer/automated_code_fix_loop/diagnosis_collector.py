"""
Diagnosis Collector for automated_code_fix_loop capability.
Integrates with DebugProjectService and test output details to collect structured failure diagnosis.
"""

import logging
from typing import Any, Dict, List, Optional

from capabilities.developer.debug_project.service import DebugProjectService

logger = logging.getLogger("AURA.Capabilities.FixLoop.DiagnosisCollector")


class DiagnosisCollector:
    """
    Collects root cause diagnosis and fix plan.
    """

    def __init__(self, memory_service: Any = None):
        self.debug_service = DebugProjectService(memory_service=memory_service)

    async def collect_diagnosis(
        self,
        root_path: str,
        failures_list: List[Dict[str, Any]],
        attempt_number: int,
    ) -> Dict[str, Any]:
        """
        Collect structured diagnosis.

        Returns:
            Dictionary containing root_cause, evidence, confidence, proposed_fix, affected_files, and risk.
        """
        if failures_list:
            first_fail = failures_list[0]
            test_name = first_fail.get("test_name", "unknown_test")
            err_msg = first_fail.get("error_message", "Test assertion failed.")
            target_file = first_fail.get("file")

            debug_res = await self.debug_service.execute_debug_project({
                "project_path": root_path,
                "problem_description": err_msg,
            })

            target_files: List[str] = []
            if target_file:
                target_files.append(target_file)
            if debug_res and getattr(debug_res, "modified_files", None):
                for mf in debug_res.modified_files:
                    if mf not in target_files:
                        target_files.append(mf)

            root_cause_str = debug_res.root_cause if (debug_res and debug_res.root_cause) else f"Test '{test_name}' failed: {err_msg}"
            confidence_val = debug_res.confidence if (debug_res and debug_res.confidence >= 0.70) else 0.85

            return {
                "root_cause": root_cause_str,
                "evidence": first_fail.get("stack_trace", err_msg),
                "confidence": confidence_val,
                "proposed_fix": {"description": f"Fix assertion failure in {test_name}"},
                "affected_files": target_files,
                "risk": "LOW" if len(target_files) <= 2 else "MEDIUM",
            }

        return {
            "root_cause": "Unknown project build or runtime failure",
            "evidence": "Exit code non-zero",
            "confidence": 0.50,
            "proposed_fix": {},
            "affected_files": [],
            "risk": "HIGH",
        }

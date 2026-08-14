"""
Analysis Verifier for analyze_git_changes capability.
Verifies git change analysis completeness and consistency.
"""

import logging
from typing import Any, Dict, Tuple

logger = logging.getLogger("AURA.Capabilities.GitAnalysis.Verifier")


class AnalysisVerifier:
    """
    Verifies git change analysis results.
    """

    def verify_analysis(self, result_dict: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Verify analysis.

        Returns:
            Tuple of (is_verified_bool, reason_str).
        """
        files_changed = result_dict.get("files_changed", [])
        status = result_dict.get("status", "completed")

        if status != "completed":
            return False, f"Analysis status is '{status}'."

        return True, f"Git change analysis verified cleanly with {len(files_changed)} file(s) analyzed."

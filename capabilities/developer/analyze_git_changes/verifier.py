import logging
from typing import Any, Dict, Tuple

logger = logging.getLogger("AURA.Capabilities.GitAnalysis.Verifier")


class AnalysisVerifier:
    def verify_analysis(self, result_dict: Dict[str, Any]) -> Tuple[bool, str]:
        files_changed = result_dict.get("files_changed", [])
        status = result_dict.get("status", "completed")

        if status != "completed":
            return False, f"Analysis status is '{status}'."

        return True, f"Git change analysis verified cleanly with {len(files_changed)} file(s) analyzed."

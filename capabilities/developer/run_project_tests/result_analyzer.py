import logging
from typing import Any, Dict, List

from capabilities.developer.run_project_tests.models import TestFailureDetail

logger = logging.getLogger("AURA.Capabilities.RunTests.ResultAnalyzer")


class ResultAnalyzer:
    def analyze_results(
        self,
        counts: Dict[str, int],
        failures: List[TestFailureDetail],
    ) -> Dict[str, Any]:
        return {
            "total_discovered": counts.get("discovered", 0),
            "total_run": counts.get("run", 0),
            "passed_count": counts.get("passed", 0),
            "failed_count": counts.get("failed", 0),
            "skipped_count": counts.get("skipped", 0),
            "failure_details": [f.to_dict() for f in failures],
        }

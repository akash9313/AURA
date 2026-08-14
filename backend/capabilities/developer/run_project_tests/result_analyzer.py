"""
Result Analyzer for run_project_tests capability.
Analyzes test failure patterns and aggregates execution metrics.
"""

import logging
from typing import Any, Dict, List

from capabilities.developer.run_project_tests.models import TestFailureDetail

logger = logging.getLogger("AURA.Capabilities.RunTests.ResultAnalyzer")


class ResultAnalyzer:
    """
    Analyzes test execution metrics and failure details.
    """

    def analyze_results(
        self,
        counts: Dict[str, int],
        failures: List[TestFailureDetail],
    ) -> Dict[str, Any]:
        """
        Aggregate test metrics.

        Returns:
            Dictionary of aggregated summary information.
        """
        return {
            "total_discovered": counts.get("discovered", 0),
            "total_run": counts.get("run", 0),
            "passed_count": counts.get("passed", 0),
            "failed_count": counts.get("failed", 0),
            "skipped_count": counts.get("skipped", 0),
            "failure_details": [f.to_dict() for f in failures],
        }

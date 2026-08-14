"""
observability_dashboard Test View Aggregator.
Consumes test execution results from run_project_tests with scope classification.
"""

import json
import os
import time
from typing import Any, Dict, Optional


class TestViewAggregator:
    """Aggregates test runner output views."""

    @staticmethod
    def get_test_status(
        project_path: Optional[str] = None,
        freshness_threshold: float = 300.0,
        provided_test_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Gathers test status from existing test execution records.
        Distinguishes FULL_SUITE, TARGETED, PARTIAL, and NOT_RUN.
        """
        now = time.time()

        if provided_test_data:
            ts = provided_test_data.get("timestamp") or provided_test_data.get("last_run") or now
            age = now - ts
            freshness = "FRESH" if age <= freshness_threshold else "STALE"
            return {
                "last_run": ts,
                "test_framework": provided_test_data.get("test_framework") or provided_test_data.get("framework", "unittest"),
                "tests_run": provided_test_data.get("tests_run") or provided_test_data.get("total", 0),
                "passed": provided_test_data.get("passed", 0),
                "failed": provided_test_data.get("failed", 0),
                "skipped": provided_test_data.get("skipped", 0),
                "coverage": provided_test_data.get("coverage"),
                "status": provided_test_data.get("status", "PASSED"),
                "scope": provided_test_data.get("scope", "FULL_SUITE"),
                "freshness": freshness,
                "timestamp": ts,
            }

        if project_path and os.path.exists(project_path):
            test_meta = os.path.join(project_path, ".aura", "test_results.json")
            if os.path.exists(test_meta):
                try:
                    with open(test_meta, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    ts = data.get("timestamp") or data.get("last_run") or now
                    age = now - ts
                    freshness = "FRESH" if age <= freshness_threshold else "STALE"
                    return {
                        "last_run": ts,
                        "test_framework": data.get("test_framework", "unittest"),
                        "tests_run": data.get("tests_run", 0),
                        "passed": data.get("passed", 0),
                        "failed": data.get("failed", 0),
                        "skipped": data.get("skipped", 0),
                        "coverage": data.get("coverage"),
                        "status": data.get("status", "PASSED"),
                        "scope": data.get("scope", "FULL_SUITE"),
                        "freshness": freshness,
                        "timestamp": ts,
                    }
                except Exception:
                    pass

        return {
            "last_run": 0.0,
            "test_framework": "unknown",
            "tests_run": 0,
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "coverage": None,
            "status": "NOT_RUN",
            "scope": "NOT_RUN",
            "freshness": "NOT_AVAILABLE",
            "timestamp": 0.0,
        }

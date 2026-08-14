"""
Coverage Collector for run_project_tests capability.
Collects coverage data if configured in existing project without installing new tools automatically.
"""

import json
import logging
import os
from typing import Any, Dict, Optional

logger = logging.getLogger("AURA.Capabilities.RunTests.Coverage")


class CoverageCollector:
    """
    Collects existing coverage reports.
    """

    def collect_coverage(self, root_path: str) -> Optional[Dict[str, Any]]:
        """
        Check for existing coverage report files (.coverage, coverage/coverage-final.json).

        Returns:
            Dictionary of coverage metrics or None.
        """
        root_path = os.path.abspath(root_path)

        # Check coverage/coverage-final.json (Jest/Istanbul)
        json_cov = os.path.join(root_path, "coverage", "coverage-final.json")
        if os.path.exists(json_cov):
            try:
                with open(json_cov, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return {"files_covered": len(data), "format": "istanbul"}
            except Exception:
                pass

        # Check .coverage (Python coverage.py)
        if os.path.exists(os.path.join(root_path, ".coverage")):
            return {"format": "coverage.py", "available": True}

        return None

"""
Test Analyzer for review_code_changes capability.
Inspects test coverage gaps for changed files and modules.
"""

import logging
import os
import uuid
from typing import Any, Dict, List, Optional, Tuple

from capabilities.developer.review_code_changes.models import ReviewFinding

logger = logging.getLogger("AURA.Capabilities.ReviewCode.TestAnalyzer")


class TestAnalyzer:
    """
    Analyzes test coverage and testing gaps.
    """

    def analyze_test_coverage(
        self,
        root_path: str,
        changed_files: List[str],
    ) -> Tuple[List[ReviewFinding], Dict[str, Any]]:
        """
        Analyze test presence and coverage gaps for changed files.

        Returns:
            Tuple of (findings_list, summary_stats_dict).
        """
        root_path = os.path.abspath(root_path)
        findings: List[ReviewFinding] = []
        stats: Dict[str, Any] = {"changed_files": len(changed_files), "test_files_found": 0, "has_test_suite": False}

        # Check if project has a test directory or test files
        test_dir_exists = os.path.exists(os.path.join(root_path, "tests")) or os.path.exists(os.path.join(root_path, "test"))
        stats["has_test_suite"] = test_dir_exists

        source_files = [f for f in changed_files if not ("test" in f.lower() or "spec" in f.lower()) and f.endswith((".py", ".js", ".ts", ".dart", ".java"))]
        test_files = [f for f in changed_files if "test" in f.lower() or "spec" in f.lower()]
        stats["test_files_found"] = len(test_files)

        if test_dir_exists and source_files and not test_files:
            for sf in source_files:
                findings.append(ReviewFinding(
                    finding_id=f"TST-{uuid.uuid4().hex[:8]}",
                    severity="LOW",
                    category="testing_gap",
                    title="Missing Test Coverage",
                    description=f"Source file '{sf}' was modified or created without corresponding test updates.",
                    file=sf,
                    line=None,
                    evidence=f"File {sf} modified without matching test file in change set.",
                    impact="Untested code changes increase regression risk during future updates.",
                    recommendation="Add unit tests covering new functions or edge cases.",
                    confidence=0.75,
                ))

        logger.info(f"Test Analysis completed. Changed source files: {len(source_files)}, Test files: {len(test_files)}")
        return findings, stats

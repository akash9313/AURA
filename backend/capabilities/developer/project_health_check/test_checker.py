"""
Test Checker for project_health_check capability.
Inspects test directory presence and test files.
"""

import logging
import os
import uuid
from typing import Any, Dict, List, Tuple

from capabilities.developer.project_health_check.models import HealthFinding
from capabilities.developer.run_project_tests.test_discovery import TestDiscovery

logger = logging.getLogger("AURA.Capabilities.HealthCheck.TestChecker")


class TestChecker:
    """
    Checks project test health.
    """

    def __init__(self):
        self.discovery = TestDiscovery()

    def check_tests(self, root_path: str) -> Tuple[List[HealthFinding], List[str], List[str]]:
        """
        Check test setup.

        Returns:
            Tuple of (findings_list, passed_checks_list, skipped_checks_list).
        """
        root_path = os.path.abspath(root_path)
        findings: List[HealthFinding] = []
        passed: List[str] = []
        skipped: List[str] = []

        setup = self.discovery.discover_test_setup(root_path)
        test_files = setup.get("test_files", [])

        if test_files:
            passed.append(f"Test suite present ({len(test_files)} test files discovered)")
        else:
            findings.append(HealthFinding(
                finding_id=f"TST-{uuid.uuid4().hex[:8]}",
                severity="MEDIUM",
                category="test",
                title="Missing Unit Tests",
                description="No unit test files were discovered in the project.",
                evidence="0 test files discovered",
                recommendation="Add unit tests to verify application correctness.",
                confidence=0.85,
            ))

        logger.info(f"Test Health Check completed. Found {len(findings)} issues.")
        return findings, passed, skipped

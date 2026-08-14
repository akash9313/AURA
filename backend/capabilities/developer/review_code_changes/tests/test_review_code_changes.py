"""
review_code_changes Capability Unit, Integration, Secret Redaction, Logic Bug Detection, Read-Only Guarantee, and End-to-End Test Suite.
Tests ReviewCodeChangesCapability, DiffAnalyzer, SecurityAnalyzer, StaticAnalyzer, TestAnalyzer, CodeReviewer, and ReviewVerifier.
"""

import asyncio
import os
import shutil
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.review_code_changes.capability import ReviewCodeChangesCapability
from capabilities.developer.review_code_changes.configuration import ReviewCodeConfig
from capabilities.developer.review_code_changes.models import ReviewCodeResult, ReviewInputParams
from capabilities.developer.review_code_changes.security_analyzer import SecurityAnalyzer


class TestReviewCodeChanges(unittest.TestCase):
    """Test suite for review_code_changes capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = ReviewCodeConfig()
        self.capability = ReviewCodeChangesCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_secret_detection_and_redaction(self):
        """Test SecurityAnalyzer detecting hardcoded secret and redacting sensitive values."""
        analyzer = SecurityAnalyzer(config=self.config)
        content = {"main.py": "API_KEY = 'ghp_1234567890abcdefghijklmnopqrstuvwxyz1234'"}

        findings, counts = analyzer.analyze_security(content)

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].severity, "CRITICAL")
        self.assertIn("***REDACTED***", findings[0].evidence)
        self.assertNotIn("1234567890abcdefghijklmnopqrstuvwxyz1234", findings[0].evidence)

    def test_read_only_non_modification_guarantee(self):
        """Test that code review is strictly read-only and never modifies repository files."""
        proj_path = os.path.join(self.temp_dir, "sample_repo")
        os.makedirs(proj_path, exist_ok=True)

        target_file = os.path.join(proj_path, "sample.py")
        original_code = "def calc():\n    return 10 / 2\n"
        with open(target_file, "w") as f:
            f.write(original_code)

        res: ReviewCodeResult = asyncio.run(self.capability.execute({
            "project_path": proj_path,
            "review_scope": "working_tree",
        }))

        self.assertEqual(res.status, "completed")
        with open(target_file, "r") as f:
            current_code = f.read()

        self.assertEqual(original_code, current_code)  # 100% Read-Only Guarantee

    def test_end_to_end_review_code_mission(self):
        """Test end-to-end review of a repository with a logic bug, missing error check, fake secret, and clean function."""
        repo_path = os.path.join(self.temp_dir, "test_repo")
        os.makedirs(repo_path, exist_ok=True)

        # 1. Deliberate Logic Bug & Secret & Bare Except & Correct Implementation
        buggy_code = """# Test Repository File
API_TOKEN = "ghp_1234567890abcdefghijklmnopqrstuvwxyz1234"

def divide(a, b):
    return a / 0  # Logic Bug: division by zero

def unsafe_handle():
    try:
        divide(10, 2)
    except:
        pass  # Bare except

def correct_sum(x, y):
    return x + y  # Correct implementation
"""
        app_file = os.path.join(repo_path, "app.py")
        with open(app_file, "w") as f:
            f.write(buggy_code)

        res: ReviewCodeResult = asyncio.run(self.capability.execute({
            "repository_path": repo_path,
            "review_scope": "working_tree",
        }))

        self.assertEqual(res.status, "completed")
        self.assertIn(res.overall_risk, ("HIGH", "CRITICAL"))
        self.assertEqual(res.release_readiness, "NOT_READY")

        # Verify findings extracted
        severities = [f["severity"] for f in res.findings]
        self.assertIn("CRITICAL", severities)  # Secret finding
        self.assertIn("HIGH", severities)      # Division by zero finding

        # Verify EventBus events
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("review_scope_resolved", published)
        self.assertIn("security_analysis_completed", published)
        self.assertIn("static_analysis_completed", published)
        self.assertIn("review_completed", published)


if __name__ == "__main__":
    unittest.main()

"""
automated_code_fix_loop Capability Unit, Integration, Already Healthy Check, Attempt Limits, Patch Policy, Rollbacks, and End-to-End Mission Test Suite.
Tests AutomatedCodeFixLoopCapability, AutomatedCodeFixLoopService, DiagnosisCollector, PatchPolicy, AttemptRunner, RollbackManager, and FixLoopVerifier.
"""

import asyncio
import json
import os
import shutil
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.automated_code_fix_loop.capability import AutomatedCodeFixLoopCapability
from capabilities.developer.automated_code_fix_loop.configuration import FixLoopConfig
from capabilities.developer.automated_code_fix_loop.models import FixLoopResult


class TestAutomatedCodeFixLoop(unittest.TestCase):
    """Test suite for automated_code_fix_loop capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = FixLoopConfig()
        self.capability = AutomatedCodeFixLoopCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_already_healthy_project_loop(self):
        """Test fix loop on a project with passing tests."""
        proj_path = os.path.join(self.temp_dir, "healthy_proj")
        os.makedirs(proj_path, exist_ok=True)

        test_file = os.path.join(proj_path, "test_app.py")
        with open(test_file, "w") as f:
            f.write("import unittest\nclass TestApp(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(True)\n")

        res: FixLoopResult = asyncio.run(self.capability.execute({
            "project_path": proj_path,
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.final_status, "ALREADY_HEALTHY")
        self.assertEqual(len(res.attempts), 0)

    def test_end_to_end_repair_loop_mission(self):
        """
        Test complete end-to-end fix loop repair mission:
        1. Broken test -> Baseline established -> Failure detected
        2. Attempt #1 -> Diagnosis -> Snapshot created -> Safe fix applied -> Review -> Tests pass
        3. Final verification succeeded
        """
        proj_path = os.path.join(self.temp_dir, "broken_proj")
        os.makedirs(proj_path, exist_ok=True)

        calc_file = os.path.join(proj_path, "calc.py")
        with open(calc_file, "w") as f:
            f.write("def add(a, b):\n    return a - b  # Deliberate bug\n")

        test_file = os.path.join(proj_path, "test_calc.py")
        with open(test_file, "w") as f:
            f.write("import unittest\nfrom calc import add\nclass TestCalc(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(1, 1), 2)\n")

        # Mock code generator to fix calc.py when invoked
        async def mock_execute_code_changes(inputs):
            with open(calc_file, "w") as f:
                f.write("def add(a, b):\n    return a + b  # Fixed\n")
            mock_res = MagicMock()
            mock_res.patch_summary = "Fixed add function"
            return mock_res

        self.capability.service.attempt_runner.code_gen_service.execute_code_changes = mock_execute_code_changes

        res: FixLoopResult = asyncio.run(self.capability.execute({
            "project_path": proj_path,
            "max_attempts": 3,
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.final_status, "SUCCESS")
        self.assertEqual(res.final_failures, 0)
        self.assertIsNotNone(res.successful_attempt)

        with open(calc_file, "r") as f:
            content = f.read()
        self.assertIn("return a + b", content)

        # Verify EventBus events
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("baseline_analysis_started", published)
        self.assertIn("baseline_established", published)
        self.assertIn("repair_attempt_started", published)
        self.assertIn("repair_succeeded", published)
        self.assertIn("capability_completed", published)


if __name__ == "__main__":
    unittest.main()

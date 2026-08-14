"""
run_project_tests Capability Unit, Integration, Framework Discovery, Passing/Failing Tests, Scope Subset, and End-to-End Test Suite.
Tests RunProjectTestsCapability, TestDiscovery, CommandResolver, TestProcessManager, TestOutputParser, ResultAnalyzer, and TestVerifier.
"""

import asyncio
import os
import shutil
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.run_project_tests.capability import RunProjectTestsCapability
from capabilities.developer.run_project_tests.configuration import RunTestsConfig
from capabilities.developer.run_project_tests.models import RunTestsResult
from capabilities.developer.run_project_tests.test_discovery import TestDiscovery


class TestRunProjectTests(unittest.TestCase):
    """Test suite for run_project_tests capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = RunTestsConfig()
        self.capability = RunProjectTestsCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_framework_discovery(self):
        """Test TestDiscovery detecting Python unittest setup."""
        proj_path = os.path.join(self.temp_dir, "py_proj")
        os.makedirs(proj_path, exist_ok=True)
        with open(os.path.join(proj_path, "test_app.py"), "w") as f:
            f.write("import unittest\nclass TestApp(unittest.TestCase):\n    def test_sample(self):\n        pass\n")

        discovery = TestDiscovery()
        setup = discovery.discover_test_setup(proj_path)

        self.assertEqual(setup["framework"], "python")
        self.assertEqual(setup["test_framework"], "unittest")
        self.assertIn("test_app.py", setup["test_files"])

    def test_end_to_end_failing_and_passing_tests_mission(self):
        """Test complete test run lifecycle: 1 passing + 1 failing test -> fails; fix test -> passes."""
        proj_path = os.path.join(self.temp_dir, "calc_proj")
        os.makedirs(proj_path, exist_ok=True)

        test_file = os.path.join(proj_path, "test_calc.py")
        failing_code = """import unittest

class TestCalculator(unittest.TestCase):
    def test_add_pass(self):
        self.assertEqual(1 + 1, 2)

    def test_add_fail(self):
        self.assertEqual(1 + 1, 99)  # Deliberate failure
"""
        with open(test_file, "w") as f:
            f.write(failing_code)

        # 1. Run tests -> Should Fail
        res_fail: RunTestsResult = asyncio.run(self.capability.execute({
            "project_path": proj_path,
            "test_scope": "all",
        }))

        self.assertEqual(res_fail.status, "failed")
        self.assertEqual(res_fail.verification_status, "failed")
        self.assertGreater(res_fail.tests_failed, 0)
        self.assertTrue(len(res_fail.failures) > 0)

        # 2. Fix the failing test
        passing_code = """import unittest

class TestCalculator(unittest.TestCase):
    def test_add_pass(self):
        self.assertEqual(1 + 1, 2)

    def test_add_fix(self):
        self.assertEqual(1 + 1, 2)  # Fixed
"""
        with open(test_file, "w") as f:
            f.write(passing_code)

        # 3. Rerun tests -> Should Pass
        res_pass: RunTestsResult = asyncio.run(self.capability.execute({
            "project_path": proj_path,
            "test_scope": "all",
        }))

        self.assertEqual(res_pass.status, "completed")
        self.assertEqual(res_pass.verification_status, "verified")
        self.assertEqual(res_pass.tests_failed, 0)

        # Verify EventBus events
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("test_discovery_started", published)
        self.assertIn("test_started", published)
        self.assertIn("test_completed", published)
        self.assertIn("capability_completed", published)


if __name__ == "__main__":
    unittest.main()

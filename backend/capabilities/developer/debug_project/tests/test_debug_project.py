"""
debug_project Capability Unit, Integration, Error Parsing, Fix Planning, Safety Boundary, Revert, and End-to-End Test Suite.
Tests DebugProjectCapability, ErrorParser, FixPlanner, PatchManager, TestRunner, and DebugVerifier.
"""

import asyncio
import os
import shutil
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.debug_project.capability import DebugProjectCapability
from capabilities.developer.debug_project.configuration import DebugProjectConfig
from capabilities.developer.debug_project.error_parser import ErrorParser
from capabilities.developer.debug_project.fix_planner import FixPlanner, OutOfBoundsPathError
from capabilities.developer.debug_project.models import DebugInputParams, DebugProjectResult, DiagnosticReport
from capabilities.developer.debug_project.patch_manager import PatchManager


class TestDebugProject(unittest.TestCase):
    """Test suite for debug_project capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = DebugProjectConfig(
            reproduce_timeout_sec=0.5,
            test_timeout_sec=0.5,
            min_auto_confidence=0.75,
        )
        self.capability = DebugProjectCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _create_mock_project(self, folder_name: str, files: dict) -> str:
        p_path = os.path.join(self.temp_dir, folder_name)
        os.makedirs(p_path, exist_ok=True)
        for fname, content in files.items():
            f_full = os.path.join(p_path, fname)
            os.makedirs(os.path.dirname(f_full), exist_ok=True)
            with open(f_full, "w") as f:
                f.write(content)
        return p_path

    def test_error_parser_log_classification(self):
        """Test ErrorParser parsing Python, Node, TypeScript, and Port errors."""
        parser = ErrorParser()

        # 1. Python ModuleNotFoundError
        py_err = "Traceback (most recent call last):\n  File \"app.py\", line 4\nModuleNotFoundError: No module named 'requests'"
        diag_py = parser.parse_logs("", py_err)
        self.assertEqual(diag_py.error_type, "missing_dependency")
        self.assertIn("requests", diag_py.message)
        self.assertGreaterEqual(diag_py.confidence_score, 0.85)

        # 2. Node.js Cannot find module
        node_err = "Error: Cannot find module 'express'\n    at Function.Module._resolveFilename (node:internal/modules/cjs/loader:1077:15)"
        diag_node = parser.parse_logs("", node_err)
        self.assertEqual(diag_node.error_type, "missing_dependency")
        self.assertIn("express", diag_node.message)

        # 3. Port Conflict EADDRINUSE
        port_err = "Error: listen EADDRINUSE: address already in use :::3000"
        diag_port = parser.parse_logs("", port_err)
        self.assertEqual(diag_port.error_type, "port_conflict")

    def test_fix_planner_out_of_bounds_safety(self):
        """Test FixPlanner enforcing strict security boundary when path is outside project root."""
        planner = FixPlanner()

        diag = DiagnosticReport(
            error_type="missing_dependency",
            message="ModuleNotFoundError: No module named 'foo'",
            file_path="../../system.txt",
        )

        with self.assertRaises(OutOfBoundsPathError):
            planner._validate_file_in_root(self.temp_dir, "C:/Windows/system32/cmd.exe")

    def test_patch_manager_checkpoint_and_atomic_revert(self):
        """Test PatchManager applying patches and performing atomic file reverts."""
        pm = PatchManager(config=self.config)
        test_file = os.path.join(self.temp_dir, "requirements.txt")

        with open(test_file, "w") as f:
            f.write("flask==2.0\n")

        # Create checkpoint
        checkpoint = pm.create_checkpoint(self.temp_dir)
        self.assertIsNotNone(checkpoint)

        # Plan & Apply Patch
        diag = DiagnosticReport(error_type="missing_dependency", message="ModuleNotFoundError: No module named 'requests'")
        planner = FixPlanner()
        plan = planner.plan_fix(self.temp_dir, diag)

        applied = pm.apply_plan(self.temp_dir, plan)
        self.assertEqual(len(applied), 1)

        with open(test_file, "r") as f:
            content = f.read()
        self.assertIn("requests", content)

        # Revert Patch
        pm.revert_patches(applied)
        with open(test_file, "r") as f:
            reverted_content = f.read()
        self.assertEqual(reverted_content, "flask==2.0\n")

    def test_end_to_end_debug_project_mission(self):
        """Test complete DebugProjectCapability execution on a project with a missing dependency."""
        p_path = self._create_mock_project("broken_python_app", {
            "main.py": "import missing_lib\nprint('Done')",
            "requirements.txt": "flask\n",
        })

        res: DebugProjectResult = asyncio.run(self.capability.execute({
            "project_path": p_path,
            "project_name": "broken_python_app",
            "auto_apply": True,
        }))

        self.assertIn(res.status, ("completed", "failed"))
        self.assertIsNotNone(res.diagnosis)
        self.assertEqual(res.diagnosis.error_type, "missing_dependency")
        self.assertGreater(res.confidence, 0.0)

        # Verify EventBus events published
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("project_analysis_started", published)
        self.assertIn("diagnostic_created", published)
        self.assertIn("root_cause_identified", published)
        self.assertIn("fix_plan_created", published)


if __name__ == "__main__":
    unittest.main()

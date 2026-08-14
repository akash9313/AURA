"""
run_project Capability Unit, Integration, Command Resolution, Port Conflict, Output Monitoring, and End-to-End Mission Test Suite.
Tests RunProjectCapability, CommandResolver, PortDetector, OutputMonitor, ProcessManager, and RunProjectVerifier.
"""

import asyncio
import os
import shutil
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.run_project.capability import RunProjectCapability
from capabilities.developer.run_project.command_resolver import CommandResolver, UnsafeCommandError
from capabilities.developer.run_project.configuration import RunProjectConfig
from capabilities.developer.run_project.models import ProcessState, RunProjectInputParams, RunProjectResult
from capabilities.developer.run_project.output_monitor import OutputMonitor
from capabilities.developer.run_project.port_detector import PortDetector


class TestRunProject(unittest.TestCase):
    """Test suite for run_project capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = RunProjectConfig(
            readiness_timeout_sec=1.5,
            startup_timeout_sec=2.0,
        )
        self.capability = RunProjectCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        # Process cleanup
        for proc in list(self.capability.service.process_manager._active_processes.values()):
            try:
                asyncio.run(proc.terminate())
            except Exception:
                pass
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

    def test_command_resolver_node_python_flutter(self):
        """Test CommandResolver resolving package.json scripts, Python entrypoints, and Flutter commands."""
        resolver = CommandResolver(config=self.config)

        # 1. Node Project
        node_path = self._create_mock_project("node_app", {
            "package.json": '{"name":"node_app","scripts":{"dev":"next dev"}}'
        })
        cmd, p_type, pkg_mgr, port = resolver.resolve_command(node_path)
        self.assertEqual(cmd, "npm run dev")
        self.assertEqual(pkg_mgr, "npm")
        self.assertEqual(port, 3000)

        # 2. Python Django Project
        py_path = self._create_mock_project("django_app", {
            "manage.py": "# Django manage script",
            "requirements.txt": "django==4.2",
        })
        cmd_py, p_type_py, pkg_mgr_py, port_py = resolver.resolve_command(py_path)
        self.assertEqual(cmd_py, "python manage.py runserver")
        self.assertEqual(p_type_py, "python")
        self.assertEqual(port_py, 8000)

        # 3. Flutter Project
        fl_path = self._create_mock_project("flutter_app", {
            "pubspec.yaml": "name: flutter_app\ndependencies:\n  flutter:\n    sdk: flutter",
        })
        cmd_fl, p_type_fl, pkg_mgr_fl, _ = resolver.resolve_command(fl_path)
        self.assertEqual(cmd_fl, "flutter run")
        self.assertEqual(p_type_fl, "flutter")

    def test_security_policy_enforcement(self):
        """Test UnsafeCommandError when resolving non-allowlisted commands."""
        resolver = CommandResolver(config=self.config)
        with self.assertRaises(UnsafeCommandError):
            resolver._validate_security_policy("rm -rf /")

        with self.assertRaises(UnsafeCommandError):
            resolver._validate_security_policy("powershell Remove-Item C:\\ -Recurse")

    def test_output_monitor_readiness_parsing(self):
        """Test OutputMonitor parsing startup completed and readiness signals."""
        monitor = OutputMonitor()
        monitor.append_stdout("Building Next.js application...")
        monitor.append_stdout("Ready in 1500ms")
        monitor.append_stdout("- Local: http://localhost:3000")

        is_ready, is_failed, stdout_sum, _ = monitor.analyze_status()
        self.assertTrue(is_ready)
        self.assertFalse(is_failed)
        self.assertIn("Ready in 1500ms", stdout_sum)

    def test_port_detector_parsing(self):
        """Test PortDetector extracting listening ports from log output."""
        detector = PortDetector()
        text = "VITE v5.2.0 ready in 350 ms\n  ➜  Local:   http://localhost:5173/\n"
        port = detector.detect_port_from_output(text)
        self.assertEqual(port, 5173)

    def test_end_to_end_run_project(self):
        """Test complete RunProjectCapability execution on a Python project."""
        p_path = self._create_mock_project("sample_app", {
            "main.py": 'print("Ready in 500ms")\n'
        })

        res: RunProjectResult = asyncio.run(self.capability.execute({
            "project_path": p_path,
            "project_name": "sample_app",
        }))

        self.assertEqual(res.status, ProcessState.READY.value)
        self.assertEqual(res.command, "python main.py")
        self.assertIsNotNone(res.process_id)

        # Verify EventBus events published
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("project_analysis_started", published)
        self.assertIn("project_analyzed", published)
        self.assertIn("run_command_resolved", published)
        self.assertIn("process_started", published)
        self.assertIn("capability_completed", published)


if __name__ == "__main__":
    unittest.main()

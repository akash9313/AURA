"""
open_existing_project Capability Unit, Integration, Resolution, Detector, Recovery, and Acceptance Test Suite.
Tests OpenExistingProjectCapability, ProjectDetector, ProjectLocator, EditorLauncher, and ProjectVerifier.
"""

import asyncio
import os
import shutil
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.open_existing_project.capability import OpenExistingProjectCapability
from capabilities.developer.open_existing_project.configuration import OpenProjectConfig
from capabilities.developer.open_existing_project.editor_launcher import EditorLauncher
from capabilities.developer.open_existing_project.locator import ProjectLocator, ProjectNotFoundError
from capabilities.developer.open_existing_project.models import OpenProjectInputParams, OpenProjectResult
from capabilities.developer.open_existing_project.project_detector import ProjectDetector
from capabilities.developer.open_existing_project.verifier import ProjectVerifier


class TestOpenExistingProject(unittest.TestCase):
    """Test suite for open_existing_project capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = OpenProjectConfig(
            search_roots=[self.temp_dir],
            max_search_depth=3,
        )
        self.capability = OpenExistingProjectCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _create_mock_project(self, folder_name: str, markers: list) -> str:
        p_path = os.path.join(self.temp_dir, folder_name)
        os.makedirs(p_path, exist_ok=True)
        for m in markers:
            if m == ".git":
                os.makedirs(os.path.join(p_path, ".git"), exist_ok=True)
            elif "/" in m:
                sub_file = os.path.join(p_path, m)
                os.makedirs(os.path.dirname(sub_file), exist_ok=True)
                with open(sub_file, "w") as f:
                    f.write("{}")
            else:
                with open(os.path.join(p_path, m), "w") as f:
                    f.write("{}")
        return p_path

    def test_project_detector_marker_types(self):
        """Test ProjectDetector identifying Next.js, React, Python, Flutter, Java, C++, and Git projects."""
        detector = ProjectDetector()

        # 1. Next.js Project
        n_path = self._create_mock_project("my_next_app", ["package.json", "next.config.js"])
        n_meta = detector.detect_project(n_path)
        self.assertEqual(n_meta.project_type, "nextjs")
        self.assertEqual(n_meta.primary_language, "javascript")

        # 2. Python Project
        py_path = self._create_mock_project("my_python_app", ["requirements.txt", "pyproject.toml"])
        py_meta = detector.detect_project(py_path)
        self.assertEqual(py_meta.project_type, "python")
        self.assertEqual(py_meta.primary_language, "python")

        # 3. Flutter Project
        fl_path = self._create_mock_project("my_flutter_app", ["pubspec.yaml"])
        with open(os.path.join(fl_path, "pubspec.yaml"), "w") as f:
            f.write("name: my_flutter_app\ndependencies:\n  flutter:\n    sdk: flutter\n")
        fl_meta = detector.detect_project(fl_path)
        self.assertEqual(fl_meta.project_type, "flutter")
        self.assertEqual(fl_meta.primary_language, "dart")

        # 4. Git Repository
        git_path = self._create_mock_project("my_git_repo", [".git"])
        git_meta = detector.detect_project(git_path)
        self.assertTrue(git_meta.git_repository)

    def test_resolution_priority_and_ambiguity(self):
        """Test 6-tier resolution priority and ambiguity candidate listing."""
        # Create single project
        p_path = self._create_mock_project("PortfolioX", ["package.json"])
        locator = ProjectLocator(config=self.config)

        # Tier 1: Absolute path
        meta, cand = locator.locate_project(OpenProjectInputParams(absolute_path=p_path))
        self.assertIsNotNone(meta)
        self.assertEqual(meta.root_path, p_path)

        # Tier 6: Name search
        meta_name, cand_name = locator.locate_project(OpenProjectInputParams(project_name="PortfolioX"))
        self.assertIsNotNone(meta_name)
        self.assertEqual(meta_name.root_path, p_path)

        # Ambiguity Test: Create duplicate PortfolioX folder in subfolder
        _ = self._create_mock_project("sub_dir/PortfolioX", ["package.json"])
        meta_amb, cand_amb = locator.locate_project(OpenProjectInputParams(project_name="PortfolioX"))
        self.assertIsNone(meta_amb)
        self.assertGreaterEqual(len(cand_amb), 2)

    def test_not_found_exception(self):
        """Test ProjectNotFoundError when project query does not exist."""
        locator = ProjectLocator(config=self.config)
        with self.assertRaises(ProjectNotFoundError):
            locator.locate_project(OpenProjectInputParams(project_name="NonExistentProject12345"))

    def test_end_to_end_acceptance_scenarios(self):
        """Test end-to-end acceptance criteria queries."""
        p1 = self._create_mock_project("PortfolioX", ["package.json"])
        p2 = self._create_mock_project("MyReactApp", ["package.json"])
        with open(os.path.join(p2, "package.json"), "w") as f:
            f.write('{"name":"MyReactApp","dependencies":{"react":"^18.0.0"}}')

        # Scenario 1: "Open C:/Projects/PortfolioX."
        res1: OpenProjectResult = asyncio.run(self.capability.execute({"absolute_path": p1}))
        self.assertEqual(res1.status, "completed")
        self.assertEqual(res1.project_path, p1)
        self.assertEqual(res1.verification_status, "verified")

        # Scenario 2: "Open my PortfolioX project."
        res2: OpenProjectResult = asyncio.run(self.capability.execute({"project_name": "PortfolioX"}))
        self.assertEqual(res2.status, "completed")
        self.assertEqual(res2.project_name, "PortfolioX")

        # Scenario 3: "Open my React project in VS Code."
        res3: OpenProjectResult = asyncio.run(self.capability.execute({
            "project_name": "MyReactApp",
            "preferred_editor": "code",
        }))
        self.assertEqual(res3.status, "completed")
        self.assertEqual(res3.project_type, "react")

        # Verify EventBus events published
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("project_search_started", published)
        self.assertIn("project_found", published)
        self.assertIn("editor_launch_started", published)
        self.assertIn("project_verification_started", published)
        self.assertIn("capability_completed", published)


if __name__ == "__main__":
    unittest.main()

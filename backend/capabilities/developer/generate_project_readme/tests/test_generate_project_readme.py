"""
generate_project_readme Capability Unit, Integration, Technology Detector, Secret Safety, Preview Guard, and End-to-End Test Suite.
Tests GenerateProjectReadmeCapability, TechnologyDetector, ReadmeGenerator, FileWriter, and ReadmeVerifier.
"""

import asyncio
import json
import os
import shutil
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.generate_project_readme.capability import GenerateProjectReadmeCapability
from capabilities.developer.generate_project_readme.configuration import GenerateReadmeConfig
from capabilities.developer.generate_project_readme.file_writer import FileWriter, SecretInDocumentationError
from capabilities.developer.generate_project_readme.models import GenerateReadmeInputParams, GenerateReadmeResult
from capabilities.developer.generate_project_readme.technology_detector import TechnologyDetector


class TestGenerateProjectReadme(unittest.TestCase):
    """Test suite for generate_project_readme capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = GenerateReadmeConfig()
        self.capability = GenerateProjectReadmeCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_evidence_based_technology_detection(self):
        """Test TechnologyDetector detecting Next.js, React, and TypeScript from package.json."""
        proj_path = os.path.join(self.temp_dir, "next_app")
        os.makedirs(proj_path, exist_ok=True)

        pkg_json = os.path.join(proj_path, "package.json")
        with open(pkg_json, "w") as f:
            json.dump({
                "name": "next-app",
                "dependencies": {"next": "^14.0.0", "react": "^18.0.0"},
                "devDependencies": {"typescript": "^5.0.0"}
            }, f)

        detector = TechnologyDetector()
        techs, files, meta = detector.detect_technologies(proj_path)

        self.assertIn("Next.js", techs)
        self.assertIn("React", techs)
        self.assertIn("TypeScript", techs)
        self.assertIn("package.json", files)

    def test_secret_scanning_guard(self):
        """Test FileWriter blocking document creation if secret patterns are detected."""
        writer = FileWriter()
        with self.assertRaises(SecretInDocumentationError):
            writer._scan_for_secrets("Here is the secret API token: ghp_1234567890abcdefghijklmnopqrstuvwxyz")

    def test_preview_mode_non_modification_guard(self):
        """Test preview mode returning content without creating or modifying files on disk."""
        proj_path = os.path.join(self.temp_dir, "preview_proj")
        os.makedirs(proj_path, exist_ok=True)

        res: GenerateReadmeResult = asyncio.run(self.capability.execute({
            "project_path": proj_path,
            "mode": "preview",
        }))

        self.assertEqual(res.status, "preview_ready")
        self.assertIsNotNone(res.readme_content)
        self.assertFalse(os.path.exists(os.path.join(proj_path, "README.md")))

    def test_end_to_end_generate_readme_mission(self):
        """Test complete README.md generation and file creation for a project."""
        proj_path = os.path.join(self.temp_dir, "my_portfolio")
        os.makedirs(proj_path, exist_ok=True)

        pkg_json = os.path.join(proj_path, "package.json")
        with open(pkg_json, "w") as f:
            json.dump({
                "name": "my-portfolio",
                "description": "My Personal Developer Portfolio",
                "dependencies": {"react": "^18.0.0"},
                "scripts": {"dev": "vite", "build": "vite build"}
            }, f)

        res: GenerateReadmeResult = asyncio.run(self.capability.execute({
            "project_path": proj_path,
            "mode": "create",
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.verification_status, "verified")
        self.assertTrue(os.path.exists(res.readme_path))

        with open(res.readme_path, "r", encoding="utf-8") as f:
            content = f.read()

        self.assertIn("# my-portfolio", content)
        self.assertIn("## Tech Stack", content)
        self.assertIn("React", content)
        self.assertIn("## Available Scripts", content)

        # Verify EventBus events
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("project_analysis_started", published)
        self.assertIn("technology_detected", published)
        self.assertIn("readme_written", published)
        self.assertIn("readme_verified", published)
        self.assertIn("capability_completed", published)


if __name__ == "__main__":
    unittest.main()

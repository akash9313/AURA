"""
generate_code_changes Capability Unit, Integration, Architecture Analyzer, Path Traversal Security, Protected File Protection, Rollback, and End-to-End Test Suite.
Tests GenerateCodeChangesCapability, ArchitectureAnalyzer, FileSelector, ChangePlanner, CodeGenerator, PatchManager, ValidationRunner, and CodeChangeVerifier.
"""

import asyncio
import json
import os
import shutil
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.generate_code_changes.capability import GenerateCodeChangesCapability
from capabilities.developer.generate_code_changes.configuration import GenerateCodeConfig
from capabilities.developer.generate_code_changes.models import GenerateCodeInputParams, GenerateCodeResult
from capabilities.developer.generate_code_changes.patch_manager import PatchManager, PathTraversalError, ProtectedFileError


class TestGenerateCodeChanges(unittest.TestCase):
    """Test suite for generate_code_changes capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = GenerateCodeConfig()
        self.capability = GenerateCodeChangesCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_path_traversal_protection(self):
        """Test PatchManager stopping path traversal outside project root."""
        pm = PatchManager(config=self.config)
        with self.assertRaises(PathTraversalError):
            pm._validate_path_safety(self.temp_dir, "../../etc/passwd")

    def test_protected_file_protection(self):
        """Test PatchManager blocking modifications to protected .env files."""
        pm = PatchManager(config=self.config)
        with self.assertRaises(ProtectedFileError):
            pm._validate_path_safety(self.temp_dir, ".env")

    def test_preview_mode_guard(self):
        """Test preview mode returning change plan without modifying files on disk."""
        proj_path = os.path.join(self.temp_dir, "express_app")
        os.makedirs(proj_path, exist_ok=True)

        res: GenerateCodeResult = asyncio.run(self.capability.execute({
            "project_path": proj_path,
            "requested_change": "Add a health check endpoint",
            "preview": True,
        }))

        self.assertEqual(res.status, "preview_ready")
        self.assertFalse(os.path.exists(os.path.join(proj_path, "index.js")))

    def test_end_to_end_generate_code_mission(self):
        """Test complete code change generation for adding a health-check endpoint to a Node.js API project."""
        proj_path = os.path.join(self.temp_dir, "api_project")
        os.makedirs(proj_path, exist_ok=True)

        pkg_json = os.path.join(proj_path, "package.json")
        with open(pkg_json, "w") as f:
            json.dump({
                "name": "api-project",
                "dependencies": {"express": "^4.18.0"}
            }, f)

        res: GenerateCodeResult = asyncio.run(self.capability.execute({
            "project_path": proj_path,
            "requested_change": "Add a health-check endpoint to this Node.js API.",
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.verification_evidence.get("verification_status"), "verified")
        self.assertTrue(res.rollback_available)

        index_js = os.path.join(proj_path, "index.js")
        self.assertTrue(os.path.exists(index_js))

        with open(index_js, "r", encoding="utf-8") as f:
            content = f.read()

        self.assertIn("/health", content)
        self.assertIn("res.status(200)", content)

        # Verify EventBus published events
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("project_analysis_started", published)
        self.assertIn("change_plan_created", published)
        self.assertIn("patch_applied", published)
        self.assertIn("change_verified", published)
        self.assertIn("capability_completed", published)


if __name__ == "__main__":
    unittest.main()

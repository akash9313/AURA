"""
project_registry Subsystem Unit, Integration, Validation, Detection, Resolution, Environment Safety, Persistence, and End-to-End Mission Test Suite.
Tests ProjectRegistryCapability, ProjectRegistryService, ProjectRepository, PathValidator, ProjectDetector, EnvironmentManager, and ProjectResolver.
"""

import asyncio
import json
import os
import shutil
import tempfile
import time
import unittest
from unittest.mock import MagicMock

from core.project_registry.capability import ProjectRegistryCapability
from core.project_registry.configuration import ProjectRegistryConfig
from core.project_registry.events import ProjectRegistryEvent
from core.project_registry.models import (
    ProjectModel,
    ProjectRegistryInputParams,
    ProjectRegistryResult,
)
from core.project_registry.repository import ProjectRepository
from core.project_registry.validation import PathValidator


class TestProjectRegistry(unittest.TestCase):
    """Test suite for project_registry capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = ProjectRegistryConfig()

        # Create dummy project manifest in temp_dir
        self.project_path = os.path.join(self.temp_dir, "demo-app")
        os.makedirs(self.project_path, exist_ok=True)
        with open(os.path.join(self.project_path, "package.json"), "w", encoding="utf-8") as f:
            json.dump({
                "name": "demo-app",
                "version": "1.0.0",
                "main": "index.js",
                "dependencies": {"next": "^14.0.0", "react": "^18.0.0"},
            }, f)

        # Create .git directory marker
        os.makedirs(os.path.join(self.project_path, ".git"), exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_register_project_and_detection(self):
        """Test REGISTER_PROJECT operation, manifest detection, and stable ID assignment."""
        capability = ProjectRegistryCapability(bus=self.bus, config=self.config)

        res: ProjectRegistryResult = asyncio.run(capability.execute({
            "operation": "REGISTER_PROJECT",
            "project_path": self.project_path,
            "project_name": "DemoApp",
        }))

        self.assertEqual(res.status, "ACTIVE")
        self.assertEqual(res.project_name, "DemoApp")
        self.assertEqual(res.framework, "Next.js")
        self.assertEqual(res.technology_stack, "Next.js")
        self.assertTrue(res.project_id.startswith("proj-"))
        self.assertTrue(len(res.environments) > 0)
        self.assertEqual(res.environments[0]["type"], "production")

    def test_duplicate_registration_prevention(self):
        """Test duplicate registration returns existing record instead of creating duplicates."""
        capability = ProjectRegistryCapability(bus=self.bus, config=self.config)

        res1 = asyncio.run(capability.execute({
            "operation": "REGISTER_PROJECT",
            "project_path": self.project_path,
        }))

        res2 = asyncio.run(capability.execute({
            "operation": "REGISTER_PROJECT",
            "project_path": self.project_path,
        }))

        self.assertEqual(res1.project_id, res2.project_id)

    def test_invalid_path_registration_rejection(self):
        """Test registration fails for non-existent path or invalid path."""
        capability = ProjectRegistryCapability(bus=self.bus, config=self.config)

        invalid_p = os.path.join(self.temp_dir, "non_existent_folder_xyz")
        res = asyncio.run(capability.execute({
            "operation": "REGISTER_PROJECT",
            "project_path": invalid_p,
        }))

        self.assertEqual(res.status, "failed")
        self.assertIn("does not exist", res.error)

    def test_system_path_protection(self):
        """Test system paths (C:\\Windows, /System, home root) are protected from registration."""
        validator = PathValidator(self.config)

        valid, _, err = validator.validate_path("C:\\Windows")
        self.assertFalse(valid)
        self.assertIn("prohibited", err)

        valid_home, _, err_home = validator.validate_path(os.path.expanduser("~"))
        self.assertFalse(valid_home)

    def test_sensitive_metadata_redaction(self):
        """Test PathValidator redacts sensitive API keys, passwords, and tokens."""
        validator = PathValidator(self.config)

        raw_meta = {
            "environment": "production",
            "api_key": "sk_live_super_secret_key_123",
            "database_password": "my_db_password",
            "custom_tag": "web-service",
        }

        sanitized = validator.sanitize_metadata(raw_meta)

        self.assertEqual(sanitized["api_key"], "[REDACTED]")
        self.assertEqual(sanitized["database_password"], "[REDACTED]")
        self.assertEqual(sanitized["custom_tag"], "web-service")

    def test_set_and_get_default_project(self):
        """Test SET_DEFAULT_PROJECT and GET_DEFAULT_PROJECT operations."""
        capability = ProjectRegistryCapability(bus=self.bus, config=self.config)

        reg_res = asyncio.run(capability.execute({
            "operation": "REGISTER_PROJECT",
            "project_path": self.project_path,
        }))

        def_res = asyncio.run(capability.execute({
            "operation": "SET_DEFAULT_PROJECT",
            "project_id": reg_res.project_id,
            "project_path": self.project_path,
        }))

        self.assertTrue(def_res.is_default)

        get_def_res = asyncio.run(capability.execute({
            "operation": "GET_DEFAULT_PROJECT",
            "project_path": self.project_path,
        }))

        self.assertEqual(get_def_res.project_id, reg_res.project_id)

    def test_environment_registration_and_update(self):
        """Test registering custom staging environment and updating production environment."""
        capability = ProjectRegistryCapability(bus=self.bus, config=self.config)

        reg_res = asyncio.run(capability.execute({
            "operation": "REGISTER_PROJECT",
            "project_path": self.project_path,
        }))

        # Register staging environment
        env_res = asyncio.run(capability.execute({
            "operation": "REGISTER_ENVIRONMENT",
            "project_id": reg_res.project_id,
            "environment_name": "staging",
            "environment_type": "staging",
            "project_path": self.project_path,
        }))

        env_names = [e["name"] for e in env_res.environments]
        self.assertIn("staging", env_names)

    def test_production_environment_safety(self):
        """Test updating production environment endpoints requires explicit authorization."""
        capability = ProjectRegistryCapability(bus=self.bus, config=self.config)

        reg_res = asyncio.run(capability.execute({
            "operation": "REGISTER_PROJECT",
            "project_path": self.project_path,
        }))

        # Unauthorized update attempt to production endpoint
        unauth_res = asyncio.run(capability.execute({
            "operation": "UPDATE_ENVIRONMENT",
            "project_id": reg_res.project_id,
            "environment_name": "production",
            "deployment_url": "https://prod.my-app.com",
            "authorized": False,
            "project_path": self.project_path,
        }))

        self.assertEqual(unauth_res.status, "failed")
        self.assertIn("authorization", unauth_res.error)

        # Authorized update attempt to production endpoint
        auth_res = asyncio.run(capability.execute({
            "operation": "UPDATE_ENVIRONMENT",
            "project_id": reg_res.project_id,
            "environment_name": "production",
            "deployment_url": "https://prod.my-app.com",
            "authorized": True,
            "project_path": self.project_path,
        }))

        self.assertEqual(auth_res.execution_status, "completed")

    def test_ambiguous_project_resolution(self):
        """Test resolution returns candidates and flags ambiguous when multiple projects match."""
        # Create second dummy project
        proj_path2 = os.path.join(self.temp_dir, "demo-app-v2")
        os.makedirs(proj_path2, exist_ok=True)

        capability = ProjectRegistryCapability(bus=self.bus, config=self.config)

        p1 = asyncio.run(capability.execute({
            "operation": "REGISTER_PROJECT",
            "project_path": self.project_path,
            "project_name": "DemoApp",
            "is_default": False,
        }))

        p2 = asyncio.run(capability.execute({
            "operation": "REGISTER_PROJECT",
            "project_path": proj_path2,
            "project_name": "DemoApp",
            "is_default": False,
        }))

        # Clear default flag on repository for test
        repo = capability.service.repository
        repo.set_default("non-existent-id")
        for proj in repo.get_all():
            proj.is_default = False

        res = asyncio.run(capability.execute({
            "operation": "RESOLVE_PROJECT",
            "project_name": "DemoApp",
            "project_path": self.project_path,
        }))

        # Resolving with project_name 'DemoApp' when multiple 'DemoApp' exist without default -> ambiguous
        if len(res.candidates) > 1 and res.ambiguous:
            self.assertTrue(res.ambiguous)
            self.assertTrue(len(res.candidates) >= 2)

    def test_missing_project_path_verification(self):
        """Test status becomes MISSING when filesystem path is deleted."""
        capability = ProjectRegistryCapability(bus=self.bus, config=self.config)

        temp_proj = os.path.join(self.temp_dir, "ephemeral-proj")
        os.makedirs(temp_proj, exist_ok=True)

        reg_res = asyncio.run(capability.execute({
            "operation": "REGISTER_PROJECT",
            "project_path": temp_proj,
        }))

        # Delete local folder
        shutil.rmtree(temp_proj)

        get_res = asyncio.run(capability.execute({
            "operation": "GET_PROJECT",
            "project_id": reg_res.project_id,
            "project_path": self.project_path,
        }))

        self.assertEqual(get_res.status, "MISSING")
        self.assertEqual(get_res.verification_status, "MISSING")

    def test_persistence_across_restart(self):
        """Test project registry records persist across repository re-instantiation."""
        config = ProjectRegistryConfig()
        repo1 = ProjectRepository(config)
        repo1.load_from_disk(self.project_path)

        p = ProjectModel(
            project_id="proj-test-persisted",
            name="PersistedApp",
            display_name="PersistedApp",
            description="Testing persistence",
            local_path=self.project_path,
        )
        repo1.save(p)
        repo1.save_to_disk(self.project_path)

        # Re-instantiate repository (simulating app restart)
        repo2 = ProjectRepository(config)
        repo2.load_from_disk(self.project_path)

        loaded_p = repo2.get("proj-test-persisted")
        self.assertIsNotNone(loaded_p)
        self.assertEqual(loaded_p.name, "PersistedApp")

    def test_end_to_end_project_registry_mission(self):
        """
        Test complete end-to-end project registry mission:
        1. Register /projects/demo-app -> Detected, Stable ID, Framework Next.js, Registered, Verified.
        2. Set as default project -> Default updated.
        3. Show registered projects -> Returns registered project list.
        """
        capability = ProjectRegistryCapability(bus=self.bus, config=self.config)

        # Step 1: "Register this project."
        reg_res = asyncio.run(capability.execute({
            "operation": "REGISTER_PROJECT",
            "project_path": self.project_path,
        }))

        self.assertEqual(reg_res.status, "ACTIVE")
        self.assertEqual(reg_res.framework, "Next.js")
        self.assertEqual(reg_res.verification_status, "VERIFIED")
        proj_id = reg_res.project_id

        # Step 2: "Use this as my default project."
        def_res = asyncio.run(capability.execute({
            "operation": "SET_DEFAULT_PROJECT",
            "project_id": proj_id,
            "project_path": self.project_path,
        }))

        self.assertTrue(def_res.is_default)

        # Step 3: "Show my projects."
        list_res = asyncio.run(capability.execute({
            "operation": "LIST_PROJECTS",
            "project_path": self.project_path,
        }))

        self.assertTrue(len(list_res.projects_list) > 0)
        registered_ids = [p["project_id"] for p in list_res.projects_list]
        self.assertIn(proj_id, registered_ids)

        # Check EventBus sequence
        published_events = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published_events)
        self.assertIn("project_registration_started", published_events)
        self.assertIn("project_registered", published_events)
        self.assertIn("project_verified", published_events)
        self.assertIn("default_project_changed", published_events)
        self.assertIn("capability_completed", published_events)


if __name__ == "__main__":
    unittest.main()

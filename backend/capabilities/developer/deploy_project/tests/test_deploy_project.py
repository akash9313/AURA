"""
deploy_project Capability Unit, Integration, Provider Abstraction, Build Runner, Environment Validator, and End-to-End Test Suite.
Tests DeployProjectCapability, VercelDeploymentProvider, BuildRunner, EnvironmentValidator, and DeploymentVerifier.
"""

import asyncio
import json
import os
import shutil
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.deploy_project.capability import DeployProjectCapability
from capabilities.developer.deploy_project.configuration import DeployProjectConfig
from capabilities.developer.deploy_project.models import DeployInputParams, DeploymentState, DeployProjectResult
from capabilities.developer.deploy_project.vercel_provider import VercelDeploymentProvider


class TestDeployProject(unittest.TestCase):
    """Test suite for deploy_project capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = DeployProjectConfig(run_local_build_validation=False)
        self.provider = VercelDeploymentProvider()
        self.capability = DeployProjectCapability(
            bus=self.bus,
            config=self.config,
            provider=self.provider,
        )

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_missing_env_vars_guard(self):
        """Test EnvironmentValidator detecting missing required variables from .env.example."""
        proj_path = os.path.join(self.temp_dir, "app_with_env")
        os.makedirs(proj_path, exist_ok=True)

        example_env = os.path.join(proj_path, ".env.example")
        with open(example_env, "w") as f:
            f.write("REQUIRED_API_KEY_999=placeholder\n")

        res: DeployProjectResult = asyncio.run(self.capability.execute({
            "project_path": proj_path,
        }))

        self.assertEqual(res.status, "missing_env_vars")
        self.assertIn("REQUIRED_API_KEY_999", res.error_summary)

    def test_production_deployment_confirmation_guard(self):
        """Test production environment requiring explicit user confirmation."""
        proj_path = os.path.join(self.temp_dir, "prod_app")
        os.makedirs(proj_path, exist_ok=True)

        res: DeployProjectResult = asyncio.run(self.capability.execute({
            "project_path": proj_path,
            "deployment_environment": "production",
            "auto_confirm": False,
        }))

        self.assertEqual(res.status, "confirmation_required")
        self.assertEqual(res.deployment_status, DeploymentState.AWAITING_CONFIRMATION.value)

        # Verify event
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("deployment_confirmation_required", published)

    def test_end_to_end_vercel_preview_deployment(self):
        """Test complete preview deployment of web project to Vercel provider."""
        proj_path = os.path.join(self.temp_dir, "portfolio_x")
        os.makedirs(proj_path, exist_ok=True)

        pkg_json = os.path.join(proj_path, "package.json")
        with open(pkg_json, "w") as f:
            json.dump({
                "name": "portfolio-x",
                "version": "1.0.0",
                "scripts": {"build": "echo build success"}
            }, f)

        res: DeployProjectResult = asyncio.run(self.capability.execute({
            "project_path": proj_path,
            "deployment_provider": "vercel",
            "deployment_environment": "preview",
            "target_project": "portfolio-x",
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.provider, "vercel")
        self.assertEqual(res.environment, "preview")
        self.assertIsNotNone(res.deployment_id)
        self.assertIn("vercel.app", res.deployment_url)
        self.assertEqual(res.verification_status, "verified")

        # Verify EventBus published events
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("deployment_validation_started", published)
        self.assertIn("project_validated", published)
        self.assertIn("deployment_started", published)
        self.assertIn("deployment_ready", published)
        self.assertIn("deployment_verified", published)
        self.assertIn("capability_completed", published)


if __name__ == "__main__":
    unittest.main()

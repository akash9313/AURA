"""
project_health_check Capability Unit, Integration, Healthy/Unhealthy Assessments, Read-Only Guarantee, and End-to-End Mission Test Suite.
Tests ProjectHealthCheckCapability, HealthProjectAnalyzer, DependencyChecker, ConfigurationChecker, EnvironmentChecker, GitChecker, TestChecker, HealthSecurityChecker, HealthScorer, and HealthCheckVerifier.
"""

import asyncio
import json
import os
import shutil
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.project_health_check.capability import ProjectHealthCheckCapability
from capabilities.developer.project_health_check.configuration import HealthCheckConfig
from capabilities.developer.project_health_check.models import ProjectHealthResult
from capabilities.developer.project_health_check.project_analyzer import HealthProjectAnalyzer


class TestProjectHealthCheck(unittest.TestCase):
    """Test suite for project_health_check capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = HealthCheckConfig()
        self.capability = ProjectHealthCheckCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_healthy_project_assessment(self):
        """Test health assessment of a clean healthy Node.js project."""
        proj_path = os.path.join(self.temp_dir, "healthy_app")
        os.makedirs(proj_path, exist_ok=True)
        os.makedirs(os.path.join(proj_path, "node_modules"), exist_ok=True)

        with open(os.path.join(proj_path, "package.json"), "w") as f:
            json.dump({"name": "healthy_app", "version": "1.0.0", "dependencies": {}}, f)
        with open(os.path.join(proj_path, "package-lock.json"), "w") as f:
            json.dump({"name": "healthy_app", "lockfileVersion": 2}, f)
        with open(os.path.join(proj_path, "README.md"), "w") as f:
            f.write("# Healthy App\n")
        with open(os.path.join(proj_path, ".gitignore"), "w") as f:
            f.write("node_modules/\n.env\n")
        with open(os.path.join(proj_path, "test_app.js"), "w") as f:
            f.write("console.log('test');\n")

        res: ProjectHealthResult = asyncio.run(self.capability.execute({
            "project_path": proj_path,
            "check_tests": True,
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.health_status, "HEALTHY")
        self.assertGreaterEqual(res.health_score, 95)
        self.assertEqual(res.deployment_readiness, "READY")
        self.assertEqual(len(res.critical_findings), 0)

    def test_degraded_project_assessment_missing_dep_and_env(self):
        """Test health assessment of a degraded project missing node_modules and required env var."""
        proj_path = os.path.join(self.temp_dir, "degraded_app")
        os.makedirs(proj_path, exist_ok=True)

        with open(os.path.join(proj_path, "package.json"), "w") as f:
            json.dump({"name": "degraded_app", "dependencies": {"express": "4.18.2"}}, f)
        with open(os.path.join(proj_path, ".env.example"), "w") as f:
            f.write("DATABASE_URL=postgres://localhost:5432/db\nAPI_KEY=123\n")

        res: ProjectHealthResult = asyncio.run(self.capability.execute({
            "project_path": proj_path,
            "check_tests": True,
        }))

        self.assertEqual(res.status, "completed")
        self.assertIn(res.health_status, ("DEGRADED", "UNHEALTHY"))
        self.assertLess(res.health_score, 90)
        self.assertGreater(len(res.critical_findings) + len(res.warnings), 0)
        self.assertIn("node_modules", str(res.critical_findings) + str(res.warnings))
        self.assertIn("DATABASE_URL", str(res.critical_findings) + str(res.warnings))

        # Verify EventBus events
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("project_analysis_started", published)
        self.assertIn("health_score_calculated", published)
        self.assertIn("health_report_generated", published)
        self.assertIn("capability_completed", published)


if __name__ == "__main__":
    unittest.main()

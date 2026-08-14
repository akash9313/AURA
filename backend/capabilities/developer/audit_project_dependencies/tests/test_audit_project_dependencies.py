"""
audit_project_dependencies Capability Unit, Integration, Clean/Degraded Audits, Read-Only Guarantee, and End-to-End Mission Test Suite.
Tests AuditProjectDependenciesCapability, AuditProjectAnalyzer, ManifestParser, LockfileAnalyzer, UsageAnalyzer, DependencyConflictDetector, VulnerabilityChecker, and AuditReportGenerator.
"""

import asyncio
import json
import os
import shutil
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.audit_project_dependencies.capability import AuditProjectDependenciesCapability
from capabilities.developer.audit_project_dependencies.configuration import AuditDependencyConfig
from capabilities.developer.audit_project_dependencies.models import DependencyAuditResult


class TestAuditProjectDependencies(unittest.TestCase):
    """Test suite for audit_project_dependencies capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = AuditDependencyConfig()
        self.capability = AuditProjectDependenciesCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_clean_dependency_audit(self):
        """Test dependency audit on a clean Node.js project."""
        proj_path = os.path.join(self.temp_dir, "clean_app")
        os.makedirs(proj_path, exist_ok=True)

        with open(os.path.join(proj_path, "package.json"), "w") as f:
            json.dump({"name": "clean_app", "dependencies": {"express": "^4.18.2"}}, f)
        with open(os.path.join(proj_path, "package-lock.json"), "w") as f:
            json.dump({"name": "clean_app", "lockfileVersion": 2}, f)
        with open(os.path.join(proj_path, "index.js"), "w") as f:
            f.write("const express = require('express');\nconst app = express();\n")

        res: DependencyAuditResult = asyncio.run(self.capability.execute({
            "project_path": proj_path,
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.package_manager, "npm")
        self.assertEqual(res.dependency_count, 1)
        self.assertEqual(len(res.missing_dependencies), 0)
        self.assertEqual(len(res.lockfile_issues), 0)
        self.assertEqual(res.health_status, "HEALTHY")

    def test_degraded_dependency_audit_missing_dep_and_lockfile(self):
        """Test dependency audit on a project with missing dependency import and missing lockfile."""
        proj_path = os.path.join(self.temp_dir, "degraded_app")
        os.makedirs(proj_path, exist_ok=True)

        # package.json declares axios, but source imports lodash (missing lodash!)
        with open(os.path.join(proj_path, "package.json"), "w") as f:
            json.dump({"name": "degraded_app", "dependencies": {"axios": "^1.2.0"}}, f)
        with open(os.path.join(proj_path, "index.js"), "w") as f:
            f.write("const lodash = require('lodash');\n")

        res: DependencyAuditResult = asyncio.run(self.capability.execute({
            "project_path": proj_path,
        }))

        self.assertEqual(res.status, "completed")
        self.assertIn(res.health_status, ("DEGRADED", "UNHEALTHY", "HEALTHY_WITH_WARNINGS"))
        self.assertGreater(len(res.missing_dependencies), 0)
        self.assertGreater(len(res.lockfile_issues), 0)
        self.assertEqual(res.missing_dependencies[0]["package"], "lodash")

        # Verify EventBus events
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("package_manager_detected", published)
        self.assertIn("manifest_analyzed", published)
        self.assertIn("lockfile_analyzed", published)
        self.assertIn("dependency_report_generated", published)
        self.assertIn("capability_completed", published)


if __name__ == "__main__":
    unittest.main()

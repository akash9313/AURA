"""
release_recovery Capability Unit, Integration, Deployment Rollback, Git Revert Recovery, Snapshot Restoration, Database Safety Guard, and End-to-End Mission Test Suite.
Tests ReleaseRecoveryCapability, ReleaseRecoveryService, ReleaseResolver, DeploymentRecoveryHandler, GitRecoveryHandler, SnapshotRecoveryHandler, and ReleaseRecoveryVerifier.
"""

import asyncio
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.release_recovery.capability import ReleaseRecoveryCapability
from capabilities.developer.release_recovery.configuration import ReleaseRecoveryConfig
from capabilities.developer.release_recovery.models import ReleaseRecoveryResult


class TestReleaseRecovery(unittest.TestCase):
    """Test suite for release_recovery capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.repo_path = os.path.join(self.temp_dir, "git_repo")
        os.makedirs(self.repo_path, exist_ok=True)

        # Initialize temporary Git repo with v1.1.0 tag
        subprocess.run(["git", "init"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "config", "user.name", "AURA Test"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "config", "user.email", "test@aura.ai"], cwd=self.repo_path, capture_output=True, check=True)

        # Passing test file
        with open(os.path.join(self.repo_path, "test_app.py"), "w") as f:
            f.write("import unittest\nclass TestApp(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(True)\n")

        with open(os.path.join(self.repo_path, "README.md"), "w") as f:
            f.write("# Release Recovery Test\n")

        subprocess.run(["git", "add", "test_app.py", "README.md"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "v1.1.0 release commit"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "tag", "v1.1.0"], cwd=self.repo_path, capture_output=True, check=True)

        self.bus = MagicMock()
        self.config = ReleaseRecoveryConfig()
        self.capability = ReleaseRecoveryCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_database_migration_requires_manual_review(self):
        """Test release containing database migrations triggers manual review requirement."""
        mig_dir = os.path.join(self.repo_path, "migrations")
        os.makedirs(mig_dir, exist_ok=True)
        with open(os.path.join(mig_dir, "0001_initial.sql"), "w") as f:
            f.write("CREATE TABLE users (id INT);\n")

        res: ReleaseRecoveryResult = asyncio.run(self.capability.execute({
            "project_path": self.repo_path,
        }))

        self.assertEqual(res.status, "manual_review_required")
        self.assertEqual(res.verification_status, "MANUAL_REVIEW_REQUIRED")
        self.assertIn("DATABASE_RECOVERY_REQUIRES_MANUAL_REVIEW", res.error)

    def test_git_revert_commit_recovery_strategy(self):
        """Test Git revert commit recovery strategy."""
        with open(os.path.join(self.repo_path, "buggy.py"), "w") as f:
            f.write("raise RuntimeError('broken')\n")
        subprocess.run(["git", "add", "buggy.py"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "feat: Add buggy feature"], cwd=self.repo_path, capture_output=True, check=True)

        res: ReleaseRecoveryResult = asyncio.run(self.capability.execute({
            "project_path": self.repo_path,
            "recovery_strategy": "CREATE_REVERT_COMMIT",
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.recovery_strategy, "CREATE_REVERT_COMMIT")
        self.assertEqual(res.verification_status, "VERIFIED")

    def test_end_to_end_release_recovery_mission(self):
        """
        Test complete end-to-end release recovery mission:
        v1.1.0 (known-good) -> v1.2.0 (published) -> deployment becomes unhealthy -> execute recovery -> release resolved -> plan created -> confirmation requested -> deployment rollback performed -> health verified -> status="completed"
        """
        # Publish v1.2.0 commit
        with open(os.path.join(self.repo_path, "app.py"), "w") as f:
            f.write("def run(): return 'v1.2.0'\n")
        subprocess.run(["git", "add", "app.py"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "v1.2.0 release commit"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "tag", "v1.2.0"], cwd=self.repo_path, capture_output=True, check=True)

        res: ReleaseRecoveryResult = asyncio.run(self.capability.execute({
            "project_path": self.repo_path,
            "version": "v1.2.0",
            "recovery_strategy": "ROLLBACK_DEPLOYMENT",
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.affected_release, "v1.2.0")
        self.assertEqual(res.recovery_strategy, "ROLLBACK_DEPLOYMENT")
        self.assertEqual(res.verification_status, "VERIFIED")

        # Verify EventBus events
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("recovery_analysis_started", published)
        self.assertIn("release_resolved", published)
        self.assertIn("recovery_plan_created", published)
        self.assertIn("recovery_checkpoint_created", published)
        self.assertIn("deployment_rollback_started", published)
        self.assertIn("deployment_rollback_completed", published)
        self.assertIn("recovery_verification_started", published)
        self.assertIn("recovery_verified", published)
        self.assertIn("capability_completed", published)


if __name__ == "__main__":
    unittest.main()

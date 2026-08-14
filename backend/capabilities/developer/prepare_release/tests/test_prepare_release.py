"""
prepare_release Capability Unit, Integration, Semver Resolution, Release Validation, Blocker Detection, and End-to-End Mission Test Suite.
Tests PrepareReleaseCapability, PrepareReleaseService, VersionResolver, ReleaseValidator, and ReleaseVerifier.
"""

import asyncio
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import AsyncMock, MagicMock

from capabilities.developer.prepare_release.capability import PrepareReleaseCapability
from capabilities.developer.prepare_release.configuration import PrepareReleaseConfig
from capabilities.developer.prepare_release.models import ReleaseCandidateResult


class TestPrepareRelease(unittest.TestCase):
    """Test suite for prepare_release capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.repo_path = os.path.join(self.temp_dir, "git_repo")
        os.makedirs(self.repo_path, exist_ok=True)

        # Initialize temporary Git repo with v1.0.0 tag
        subprocess.run(["git", "init"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "config", "user.name", "AURA Test"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "config", "user.email", "test@aura.ai"], cwd=self.repo_path, capture_output=True, check=True)

        readme_p = os.path.join(self.repo_path, "README.md")
        with open(readme_p, "w") as f:
            f.write("# Prepare Release Test\n")

        subprocess.run(["git", "add", "README.md"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "Initial commit"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "tag", "v1.0.0"], cwd=self.repo_path, capture_output=True, check=True)

        self.bus = MagicMock()
        self.config = PrepareReleaseConfig()
        self.capability = PrepareReleaseCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_no_changes_no_release_required(self):
        """Test repository with no new commits requires no release."""
        res: ReleaseCandidateResult = asyncio.run(self.capability.execute({
            "repository_path": self.repo_path,
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.release_readiness, "NO_RELEASE_REQUIRED")
        self.assertEqual(res.commit_count, 0)

    def test_explicit_custom_version_override(self):
        """Test explicitly provided version is respected without automatic overriding."""
        # Add a commit
        with open(os.path.join(self.repo_path, "app.py"), "w") as f:
            f.write("print('hello')\n")
        subprocess.run(["git", "add", "app.py"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "feat: Add app"], cwd=self.repo_path, capture_output=True, check=True)

        res: ReleaseCandidateResult = asyncio.run(self.capability.execute({
            "repository_path": self.repo_path,
            "version": "2.0.0-beta.1",
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.proposed_version, "2.0.0-beta.1")
        self.assertEqual(res.release_type, "CUSTOM")

    def test_end_to_end_prepare_release_mission(self):
        """
        Test end-to-end release preparation mission:
        v1.0.0 -> Feature commit -> Bug fix commit -> Tests passing -> Prepare release candidate -> MINOR release proposed (v1.1.0), READY state
        """
        # 1. Feature commit & test file
        with open(os.path.join(self.repo_path, "test_app.py"), "w") as f:
            f.write("import unittest\nclass TestApp(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(True)\n")
        with open(os.path.join(self.repo_path, "auth.py"), "w") as f:
            f.write("def login(): return True\n")
        subprocess.run(["git", "add", "test_app.py", "auth.py"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "feat: Add user authentication service"], cwd=self.repo_path, capture_output=True, check=True)

        # 2. Bug fix commit
        with open(os.path.join(self.repo_path, "auth.py"), "a") as f:
            f.write("# Fix token expiry check\n")
        subprocess.run(["git", "add", "auth.py"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "fix: Fix token expiry validation"], cwd=self.repo_path, capture_output=True, check=True)

        # Execute prepare_release
        res: ReleaseCandidateResult = asyncio.run(self.capability.execute({
            "repository_path": self.repo_path,
            "from_ref": "v1.0.0",
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.current_version, "1.0.0")
        self.assertEqual(res.proposed_version, "1.1.0")
        self.assertEqual(res.release_type, "MINOR")
        self.assertEqual(res.blockers, [])
        self.assertEqual(res.release_readiness, "READY")
        self.assertEqual(res.commit_count, 2)
        self.assertIn("Features", res.release_notes)
        self.assertIn("Bug Fixes", res.release_notes)

        # Verify EventBus events
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("release_analysis_started", published)
        self.assertIn("version_analysis_started", published)
        self.assertIn("version_proposed", published)
        self.assertIn("release_notes_generated", published)
        self.assertIn("release_candidate_created", published)
        self.assertIn("capability_completed", published)


if __name__ == "__main__":
    unittest.main()

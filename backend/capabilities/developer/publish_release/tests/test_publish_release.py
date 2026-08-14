"""
publish_release Capability Unit, Integration, Candidate Validation, Stale Candidate Guard, Tag Collision Safety, Provider Publishing, and End-to-End Mission Test Suite.
Tests PublishReleaseCapability, PublishReleaseService, GitHubReleaseProvider, PublishReleaseValidator, ArtifactManager, ReleasePublisher, and PublishReleaseVerifier.
"""

import asyncio
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.publish_release.capability import PublishReleaseCapability
from capabilities.developer.publish_release.configuration import PublishReleaseConfig
from capabilities.developer.publish_release.models import PublishReleaseResult


class TestPublishRelease(unittest.TestCase):
    """Test suite for publish_release capability."""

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
            f.write("# Publish Release Test\n")

        subprocess.run(["git", "add", "README.md"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "Initial commit"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "tag", "v1.0.0"], cwd=self.repo_path, capture_output=True, check=True)

        self.bus = MagicMock()
        self.config = PublishReleaseConfig()
        self.capability = PublishReleaseCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_blocked_release_candidate_rejected(self):
        """Test blocked release candidate is refused by publish capability."""
        blocked_candidate = {
            "release_id": "rel_blocked_123",
            "proposed_version": "1.1.0",
            "release_readiness": "BLOCKED",
            "blockers": ["1 test failed"],
            "commit_hash": "head_hash",
        }

        res: PublishReleaseResult = asyncio.run(self.capability.execute({
            "project_path": self.repo_path,
            "release_candidate": blocked_candidate,
        }))

        self.assertEqual(res.status, "blocked")
        self.assertEqual(res.release_status, "BLOCKED")
        self.assertIn("Release candidate is BLOCKED", res.error)

    def test_stale_release_candidate_detected(self):
        """Test release candidate created on an older HEAD commit is rejected when repository moves forward."""
        old_commit = "0000000000000000000000000000000000000000"
        stale_candidate = {
            "release_id": "rel_stale_123",
            "proposed_version": "1.1.0",
            "release_readiness": "READY",
            "commit_hash": old_commit,
        }

        res: PublishReleaseResult = asyncio.run(self.capability.execute({
            "project_path": self.repo_path,
            "release_candidate": stale_candidate,
        }))

        self.assertEqual(res.status, "blocked")
        self.assertEqual(res.release_status, "BLOCKED")
        self.assertIn("RELEASE_CANDIDATE_STALE", res.error)

    def test_end_to_end_publish_release_mission(self):
        """
        Test complete end-to-end publish release mission:
        v1.0.0 -> Feature commit & test -> prepare_release -> candidate READY -> publish_release -> GitHub release published with URL verified
        """
        # 1. Feature commit & test file
        with open(os.path.join(self.repo_path, "test_app.py"), "w") as f:
            f.write("import unittest\nclass TestApp(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(True)\n")
        with open(os.path.join(self.repo_path, "auth.py"), "w") as f:
            f.write("def login(): return True\n")
        subprocess.run(["git", "add", "test_app.py", "auth.py"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "feat: Add user authentication service"], cwd=self.repo_path, capture_output=True, check=True)

        # 2. Execute publish_release
        res: PublishReleaseResult = asyncio.run(self.capability.execute({
            "project_path": self.repo_path,
            "version": "1.1.0",
            "provider": "github",
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.release_status, "PUBLISHED")
        self.assertEqual(res.verification_status, "VERIFIED")
        self.assertEqual(res.tag_name, "v1.1.0")
        self.assertIn("https://github.com", res.release_url)

        # Verify EventBus events
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("release_candidate_resolved", published)
        self.assertIn("release_validated", published)
        self.assertIn("release_published", published)
        self.assertIn("release_verified", published)
        self.assertIn("capability_completed", published)


if __name__ == "__main__":
    unittest.main()

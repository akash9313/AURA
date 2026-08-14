"""
git_push_changes Capability Unit, Integration, Credential Sanitization, Dirty Tree Check, Push Policy, and End-to-End Test Suite.
Tests GitPushChangesCapability, GitPushRepositoryProvider, RemoteManager, BranchManager, PushPolicy, and PushVerifier.
"""

import asyncio
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.git_push_changes.capability import GitPushChangesCapability
from capabilities.developer.git_push_changes.configuration import GitPushConfig
from capabilities.developer.git_push_changes.models import GitPushInputParams, GitPushResult
from capabilities.developer.git_push_changes.remote_manager import RemoteManager
from capabilities.developer.git_push_changes.repository import GitPushRepositoryProvider


class TestGitPushChanges(unittest.TestCase):
    """Test suite for git_push_changes capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = GitPushConfig()
        self.capability = GitPushChangesCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_remote_url_credential_sanitization(self):
        """Test RemoteManager sanitizing embedded username and token credentials from remote URLs."""
        provider = GitPushRepositoryProvider()

        # Mock remote URL with embedded PAT
        provider.get_remotes_sanitized = MagicMock(return_value={
            "origin": "https://john_doe:ghp_12345secret@github.com/org/repo.git"
        })

        rm = RemoteManager(provider=provider)
        name, url = rm.resolve_remote(self.temp_dir, "origin")

        self.assertEqual(name, "origin")
        self.assertNotIn("ghp_12345secret", url)
        self.assertIn("https://***@", url)

    def test_uncommitted_changes_guard(self):
        """Test PushPolicy stopping push when working tree contains uncommitted changes."""
        repo_path = os.path.join(self.temp_dir, "dirty_repo")
        os.makedirs(repo_path, exist_ok=True)
        subprocess.run(["git", "init"], cwd=repo_path, capture_output=True, text=True)

        dirty_file = os.path.join(repo_path, "draft.txt")
        with open(dirty_file, "w") as f:
            f.write("uncommitted work")

        res: GitPushResult = asyncio.run(self.capability.execute({
            "repository_path": repo_path,
        }))

        self.assertEqual(res.status, "uncommitted_changes")
        self.assertIn("Uncommitted changes exist", res.error_summary)

    def test_end_to_end_git_push_mission(self):
        """Test complete Git push execution from local repo to local bare remote repo."""
        # 1. Create bare remote repo
        bare_remote = os.path.join(self.temp_dir, "remote.git")
        os.makedirs(bare_remote, exist_ok=True)
        subprocess.run(["git", "init", "--bare"], cwd=bare_remote, capture_output=True, text=True)

        # 2. Create local repo and attach bare remote
        local_repo = os.path.join(self.temp_dir, "local_repo")
        os.makedirs(local_repo, exist_ok=True)
        subprocess.run(["git", "init"], cwd=local_repo, capture_output=True, text=True)
        subprocess.run(["git", "config", "user.name", "AURA Test"], cwd=local_repo, capture_output=True, text=True)
        subprocess.run(["git", "config", "user.email", "aura@test.local"], cwd=local_repo, capture_output=True, text=True)
        subprocess.run(["git", "remote", "add", "origin", bare_remote], cwd=local_repo, capture_output=True, text=True)

        # 3. Commit a file in local repo
        f_path = os.path.join(local_repo, "README.md")
        with open(f_path, "w") as f:
            f.write("# Initial Commit\n")
        subprocess.run(["git", "add", "README.md"], cwd=local_repo, capture_output=True, text=True)
        subprocess.run(["git", "commit", "-m", "Initial commit"], cwd=local_repo, capture_output=True, text=True)

        # 4. Execute git_push_changes
        res: GitPushResult = asyncio.run(self.capability.execute({
            "repository_path": local_repo,
            "remote_name": "origin",
            "set_upstream": True,
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.verification_status, "verified")
        self.assertIsNotNone(res.local_head)

        # Verify EventBus events published
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("repository_resolved", published)
        self.assertIn("remote_resolved", published)
        self.assertIn("push_started", published)
        self.assertIn("push_verified", published)
        self.assertIn("capability_completed", published)


if __name__ == "__main__":
    unittest.main()

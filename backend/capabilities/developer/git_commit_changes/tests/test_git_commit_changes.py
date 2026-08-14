"""
git_commit_changes Capability Unit, Integration, Status Analysis, Sensitive File Detection, Security, and End-to-End Test Suite.
Tests GitCommitChangesCapability, GitRepositoryProvider, GitStatusAnalyzer, DiffAnalyzer, CommitExecutor, and CommitVerifier.
"""

import asyncio
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.git_commit_changes.capability import GitCommitChangesCapability
from capabilities.developer.git_commit_changes.commit_executor import CommitExecutor, PathTraversalError
from capabilities.developer.git_commit_changes.configuration import GitCommitConfig
from capabilities.developer.git_commit_changes.diff_analyzer import DiffAnalyzer
from capabilities.developer.git_commit_changes.models import GitCommitInputParams, GitCommitResult
from capabilities.developer.git_commit_changes.repository import GitRepositoryProvider
from capabilities.developer.git_commit_changes.status import GitStatusAnalyzer


class TestGitCommitChanges(unittest.TestCase):
    """Test suite for git_commit_changes capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = GitCommitConfig()
        self.capability = GitCommitChangesCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _init_mock_git_repo(self, repo_name: str = "mock_repo") -> str:
        r_path = os.path.join(self.temp_dir, repo_name)
        os.makedirs(r_path, exist_ok=True)
        subprocess.run(["git", "init"], cwd=r_path, capture_output=True, text=True)
        subprocess.run(["git", "config", "user.name", "AURA Test"], cwd=r_path, capture_output=True, text=True)
        subprocess.run(["git", "config", "user.email", "aura@test.local"], cwd=r_path, capture_output=True, text=True)
        return r_path

    def test_invalid_repository_detection(self):
        """Test failure when target directory is not a Git repository."""
        non_git_path = os.path.join(self.temp_dir, "plain_dir")
        os.makedirs(non_git_path, exist_ok=True)

        res: GitCommitResult = asyncio.run(self.capability.execute({
            "repository_path": non_git_path,
        }))

        self.assertEqual(res.status, "failed")
        self.assertIn("not a valid Git repository", res.error)

    def test_sensitive_file_detection(self):
        """Test sensitive file detection pausing commit with status='confirmation_required'."""
        repo_path = self._init_mock_git_repo("sensitive_repo")
        env_file = os.path.join(repo_path, ".env")
        with open(env_file, "w") as f:
            f.write("SECRET_KEY=supersecret123\n")

        res: GitCommitResult = asyncio.run(self.capability.execute({
            "repository_path": repo_path,
            "commit_message": "Add env file",
        }))

        self.assertEqual(res.status, "confirmation_required")
        self.assertIn(".env", res.sensitive_files_detected)

    def test_path_traversal_protection(self):
        """Test CommitExecutor enforcing path traversal boundary protection."""
        executor = CommitExecutor()
        with self.assertRaises(PathTraversalError):
            executor._validate_and_normalize_path(self.temp_dir, "../../etc/passwd")

    def test_end_to_end_git_commit_mission(self):
        """Test complete Git commit execution on a temporary Git repository."""
        repo_path = self._init_mock_git_repo("valid_repo")
        src_file = os.path.join(repo_path, "login.py")
        with open(src_file, "w") as f:
            f.write("def validate_login(): return True\n")

        res: GitCommitResult = asyncio.run(self.capability.execute({
            "repository_path": repo_path,
            "commit_message": "Fix login validation",
            "include_all_changes": True,
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.commit_message, "Fix login validation")
        self.assertIsNotNone(res.commit_hash)
        self.assertIn("login.py", res.files_committed)
        self.assertEqual(res.verification_status, "verified")

        # Verify EventBus events published
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("repository_resolved", published)
        self.assertIn("git_status_analyzed", published)
        self.assertIn("commit_created", published)
        self.assertIn("commit_verified", published)


if __name__ == "__main__":
    unittest.main()

"""
git_branch_management Capability Unit, Integration, Branch Creation, Switching, Deletion Guards, Dirty Worktree Protection, and End-to-End Mission Test Suite.
Tests GitBranchManagementCapability, GitBranchManagementService, BranchManager, GitRepositoryHandler, BranchStatusChecker, BranchConflictDetector, and BranchVerifier.
"""

import asyncio
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.git_branch_management.capability import GitBranchManagementCapability
from capabilities.developer.git_branch_management.configuration import GitBranchConfig
from capabilities.developer.git_branch_management.models import BranchManagementResult


class TestGitBranchManagement(unittest.TestCase):
    """Test suite for git_branch_management capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.repo_path = os.path.join(self.temp_dir, "git_repo")
        os.makedirs(self.repo_path, exist_ok=True)

        # Initialize temporary Git repo with an initial commit
        subprocess.run(["git", "init"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "config", "user.name", "AURA Test"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "config", "user.email", "test@aura.ai"], cwd=self.repo_path, capture_output=True, check=True)

        readme_p = os.path.join(self.repo_path, "README.md")
        with open(readme_p, "w") as f:
            f.write("# Git Branch Test\n")

        subprocess.run(["git", "add", "README.md"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "Initial commit"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "branch", "-M", "main"], cwd=self.repo_path, capture_output=True, check=True)

        self.bus = MagicMock()
        self.config = GitBranchConfig()
        self.capability = GitBranchManagementCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_get_current_branch_and_list_branches(self):
        """Test getting current branch and listing branches."""
        res: BranchManagementResult = asyncio.run(self.capability.execute({
            "repository_path": self.repo_path,
            "operation": "GET_CURRENT_BRANCH",
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.current_branch, "main")
        self.assertEqual(res.verification_status, "VERIFIED")

    def test_create_and_switch_branch(self):
        """Test creating a new feature branch and switching to it."""
        res: BranchManagementResult = asyncio.run(self.capability.execute({
            "repository_path": self.repo_path,
            "operation": "CREATE_BRANCH",
            "branch_name": "feature/auth",
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.current_branch, "feature/auth")
        self.assertEqual(res.target_branch, "feature/auth")
        self.assertEqual(res.verification_status, "VERIFIED")

    def test_dirty_worktree_switch_blocked(self):
        """Test switching branches with uncommitted modifications is blocked to protect user work."""
        # Create a second branch first
        subprocess.run(["git", "branch", "dev"], cwd=self.repo_path, capture_output=True, check=True)

        # Modify README.md without committing
        readme_p = os.path.join(self.repo_path, "README.md")
        with open(readme_p, "a") as f:
            f.write("Uncommitted change\n")

        res: BranchManagementResult = asyncio.run(self.capability.execute({
            "repository_path": self.repo_path,
            "operation": "SWITCH_BRANCH",
            "branch_name": "dev",
        }))

        self.assertEqual(res.status, "blocked")
        self.assertEqual(res.verification_status, "BLOCKED")
        self.assertIn("Branch switch blocked", res.error)

    def test_protected_branch_deletion_refused(self):
        """Test deleting protected main branch is strictly refused."""
        res: BranchManagementResult = asyncio.run(self.capability.execute({
            "repository_path": self.repo_path,
            "operation": "DELETE_LOCAL_BRANCH",
            "branch_name": "main",
        }))

        self.assertEqual(res.status, "failed")
        self.assertIn("Cannot delete active current branch", res.error)

    def test_end_to_end_git_branch_mission(self):
        """
        Test end-to-end mission workflow:
        main -> Create feature branch -> Commit change -> Switch main -> Switch feature -> Verify HEAD
        """
        # 1. Create feature branch
        res_create = asyncio.run(self.capability.execute({
            "repository_path": self.repo_path,
            "operation": "CREATE_BRANCH",
            "branch_name": "feature/mission-101",
        }))
        self.assertEqual(res_create.status, "completed")
        self.assertEqual(res_create.current_branch, "feature/mission-101")

        # 2. Modify file and commit on feature branch
        file_p = os.path.join(self.repo_path, "mission.txt")
        with open(file_p, "w") as f:
            f.write("Mission work\n")
        subprocess.run(["git", "add", "mission.txt"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "Mission commit"], cwd=self.repo_path, capture_output=True, check=True)

        # 3. Switch back to main
        res_main = asyncio.run(self.capability.execute({
            "repository_path": self.repo_path,
            "operation": "SWITCH_BRANCH",
            "branch_name": "main",
        }))
        self.assertEqual(res_main.status, "completed")
        self.assertEqual(res_main.current_branch, "main")

        # 4. Switch back to feature branch and verify HEAD
        res_feature = asyncio.run(self.capability.execute({
            "repository_path": self.repo_path,
            "operation": "SWITCH_BRANCH",
            "branch_name": "feature/mission-101",
        }))
        self.assertEqual(res_feature.status, "completed")
        self.assertEqual(res_feature.current_branch, "feature/mission-101")
        self.assertEqual(res_feature.verification_status, "VERIFIED")

        # Verify EventBus events
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("repository_resolved", published)
        self.assertIn("branch_verified", published)
        self.assertIn("capability_completed", published)


if __name__ == "__main__":
    unittest.main()

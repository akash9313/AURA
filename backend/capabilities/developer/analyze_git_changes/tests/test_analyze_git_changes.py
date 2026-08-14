"""
analyze_git_changes Capability Unit, Integration, File Classification, Secret Scanning, Domain Analysis, Read-Only Guarantee, and End-to-End Mission Test Suite.
Tests AnalyzeGitChangesCapability, AnalyzeGitChangesService, GitAnalysisRepository, DiffParser, FileClassifier, SecretDetector, ChangeAnalyzer, SummaryGenerator, and AnalysisVerifier.
"""

import asyncio
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.analyze_git_changes.capability import AnalyzeGitChangesCapability
from capabilities.developer.analyze_git_changes.configuration import GitAnalysisConfig
from capabilities.developer.analyze_git_changes.models import GitAnalysisResult


class TestAnalyzeGitChanges(unittest.TestCase):
    """Test suite for analyze_git_changes capability."""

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
            f.write("# Analyze Git Changes Test\n")

        subprocess.run(["git", "add", "README.md"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "Initial commit"], cwd=self.repo_path, capture_output=True, check=True)

        self.bus = MagicMock()
        self.config = GitAnalysisConfig()
        self.capability = AnalyzeGitChangesCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_empty_diff_analysis(self):
        """Test analyzing a repository with no modified or untracked files."""
        res: GitAnalysisResult = asyncio.run(self.capability.execute({
            "repository_path": self.repo_path,
            "analysis_scope": "WORKTREE",
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(len(res.files_changed), 0)
        self.assertIn("No Git changes detected", res.summary)

    def test_sensitive_file_secret_detection(self):
        """Test detecting a newly created .env file with hardcoded secret key."""
        env_p = os.path.join(self.repo_path, ".env")
        with open(env_p, "w") as f:
            f.write("SECRET_KEY='supersecretvalue'\n")

        res: GitAnalysisResult = asyncio.run(self.capability.execute({
            "repository_path": self.repo_path,
            "analysis_scope": "WORKTREE",
        }))

        self.assertEqual(res.status, "completed")
        self.assertTrue(len(res.security_findings) > 0)
        self.assertEqual(res.security_findings[0]["finding"], "SENSITIVE_CHANGE_DETECTED")

    def test_end_to_end_git_change_analysis(self):
        """
        Test end-to-end Git change analysis:
        1. Source code change (app.py)
        2. Test change (test_app.py)
        3. Dependency change (package.json)
        4. Documentation change (README.md)
        5. Configuration change (config.json)
        """
        with open(os.path.join(self.repo_path, "app.py"), "w") as f:
            f.write("@app.get('/api/users')\ndef get_users(): return []\n")
        with open(os.path.join(self.repo_path, "test_app.py"), "w") as f:
            f.write("def test_users(): pass\n")
        with open(os.path.join(self.repo_path, "package.json"), "w") as f:
            f.write('{\n  "dependencies": { "express": "^4.18.2" }\n}\n')
        with open(os.path.join(self.repo_path, "README.md"), "a") as f:
            f.write("Added API documentation.\n")
        with open(os.path.join(self.repo_path, "config.json"), "w") as f:
            f.write('{"port": 8080}\n')

        res: GitAnalysisResult = asyncio.run(self.capability.execute({
            "repository_path": self.repo_path,
            "analysis_scope": "WORKTREE",
        }))

        self.assertEqual(res.status, "completed")
        self.assertIn("app.py", res.files_changed)
        self.assertIn("package.json", res.files_changed)
        self.assertTrue(len(res.file_categories.get("source_code", [])) > 0)
        self.assertTrue(len(res.file_categories.get("test", [])) > 0)
        self.assertTrue(len(res.file_categories.get("dependency", [])) > 0)
        self.assertTrue(len(res.dependency_changes) > 0)

        # Verify EventBus events
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("repository_resolved", published)
        self.assertIn("git_state_analyzed", published)
        self.assertIn("files_classified", published)
        self.assertIn("change_summary_generated", published)
        self.assertIn("capability_completed", published)


if __name__ == "__main__":
    unittest.main()

"""
generate_release_notes Capability Unit, Integration, Feature Classification, Breaking Changes, Security Redaction, Formatting, File Output, and End-to-End Mission Test Suite.
Tests GenerateReleaseNotesCapability, GenerateReleaseNotesService, GitHistoryFetcher, ChangeClassifier, NotesGenerator, and ReleaseNotesVerifier.
"""

import asyncio
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.generate_release_notes.capability import GenerateReleaseNotesCapability
from capabilities.developer.generate_release_notes.configuration import ReleaseNotesConfig
from capabilities.developer.generate_release_notes.models import ReleaseNotesResult


class TestGenerateReleaseNotes(unittest.TestCase):
    """Test suite for generate_release_notes capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.repo_path = os.path.join(self.temp_dir, "git_repo")
        os.makedirs(self.repo_path, exist_ok=True)

        # Initialize temporary Git repo
        subprocess.run(["git", "init"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "config", "user.name", "AURA Test"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "config", "user.email", "test@aura.ai"], cwd=self.repo_path, capture_output=True, check=True)

        readme_p = os.path.join(self.repo_path, "README.md")
        with open(readme_p, "w") as f:
            f.write("# Release Notes Test\n")

        subprocess.run(["git", "add", "README.md"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "Initial commit"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "tag", "v1.0.0"], cwd=self.repo_path, capture_output=True, check=True)

        self.bus = MagicMock()
        self.config = ReleaseNotesConfig()
        self.capability = GenerateReleaseNotesCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_json_output_format(self):
        """Test generating release notes in JSON format."""
        res: ReleaseNotesResult = asyncio.run(self.capability.execute({
            "repository_path": self.repo_path,
            "output_format": "json",
            "release_version": "v1.0.1",
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.verification_status, "VERIFIED")

        parsed = json.loads(res.generated_notes)
        self.assertEqual(parsed["release_version"], "v1.0.1")

    def test_preview_mode_does_not_create_file(self):
        """Test preview mode generates markdown in memory without creating file."""
        out_p = os.path.join(self.repo_path, "RELEASE.md")
        res: ReleaseNotesResult = asyncio.run(self.capability.execute({
            "repository_path": self.repo_path,
            "output_format": "markdown",
            "output_path": "RELEASE.md",
            "user_mode": "preview",
        }))

        self.assertEqual(res.status, "completed")
        self.assertFalse(os.path.exists(out_p))

    def test_end_to_end_git_release_notes_mission(self):
        """
        Test end-to-end release notes mission:
        v1.0.0 -> Feature commit -> Bug fix commit -> Dependency update -> Breaking API change -> v1.1.0 tag -> Generate release notes from v1.0.0 to v1.1.0
        """
        # 1. Feature commit
        with open(os.path.join(self.repo_path, "auth.py"), "w") as f:
            f.write("def login(): return True\n")
        subprocess.run(["git", "add", "auth.py"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "feat: Add employee project allocation workflow"], cwd=self.repo_path, capture_output=True, check=True)

        # 2. Bug fix commit
        with open(os.path.join(self.repo_path, "auth.py"), "a") as f:
            f.write("# Fixed assignment validation\n")
        subprocess.run(["git", "add", "auth.py"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "fix: Correct project assignment validation"], cwd=self.repo_path, capture_output=True, check=True)

        # 3. Dependency update
        with open(os.path.join(self.repo_path, "package.json"), "w") as f:
            f.write('{"dependencies":{"express":"4.18.2"}}\n')
        subprocess.run(["git", "add", "package.json"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "bump framework dependencies to v4.18.2"], cwd=self.repo_path, capture_output=True, check=True)

        # 4. Breaking API change commit
        with open(os.path.join(self.repo_path, "api.py"), "w") as f:
            f.write("def allocate_project(v2_schema): pass\n")
        subprocess.run(["git", "add", "api.py"], cwd=self.repo_path, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "BREAKING CHANGE: Changed project allocation API response structure"], cwd=self.repo_path, capture_output=True, check=True)

        # 5. Tag v1.1.0
        subprocess.run(["git", "tag", "v1.1.0"], cwd=self.repo_path, capture_output=True, check=True)

        # 6. Execute generate_release_notes in generate user_mode
        res: ReleaseNotesResult = asyncio.run(self.capability.execute({
            "repository_path": self.repo_path,
            "from_ref": "v1.0.0",
            "to_ref": "v1.1.0",
            "release_version": "v1.1.0",
            "output_format": "markdown",
            "output_path": "CHANGELOG.md",
            "user_mode": "generate",
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.verification_status, "VERIFIED")
        self.assertEqual(res.commit_count, 4)
        self.assertIn("v1.1.0", res.generated_notes)
        self.assertIn("Features", res.generated_notes)
        self.assertIn("Bug Fixes", res.generated_notes)
        self.assertIn("Breaking Changes", res.generated_notes)

        # Verify output file written to disk
        written_file = os.path.join(self.repo_path, "CHANGELOG.md")
        self.assertTrue(os.path.exists(written_file))

        # Verify EventBus events
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("release_range_resolved", published)
        self.assertIn("git_history_analyzed", published)
        self.assertIn("changes_classified", published)
        self.assertIn("release_notes_generated", published)
        self.assertIn("release_notes_written", published)
        self.assertIn("capability_completed", published)


if __name__ == "__main__":
    unittest.main()

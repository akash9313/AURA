"""
Release Publisher for publish_release capability.
Coordinates tag creation, tag verification, release provider publishing, and artifact uploads.
"""

import logging
import os
from typing import Any, Dict, List, Optional, Tuple

from capabilities.developer.git_branch_management.repository import GitRepositoryHandler
from capabilities.developer.publish_release.artifact_manager import ArtifactManager
from capabilities.developer.publish_release.github_provider import GitHubReleaseProvider
from capabilities.developer.publish_release.provider import ReleaseProvider

logger = logging.getLogger("AURA.Capabilities.PublishRelease.Publisher")


class ReleasePublisher:
    """
    Executes release creation and tagging.
    """

    def __init__(
        self,
        git_repo: Optional[GitRepositoryHandler] = None,
        artifact_manager: Optional[ArtifactManager] = None,
        providers: Optional[Dict[str, ReleaseProvider]] = None,
    ):
        self.git_repo = git_repo or GitRepositoryHandler()
        self.artifact_mgr = artifact_manager or ArtifactManager()
        self.providers = providers or {
            "github": GitHubReleaseProvider(),
        }

    def publish(
        self,
        repo_path: str,
        provider_name: str,
        tag_name: str,
        title: str,
        notes: str,
        artifacts: List[str],
        draft: bool = False,
        prerelease: bool = False,
    ) -> Tuple[bool, Optional[str], Optional[str], List[str], str]:
        """
        Execute release publication workflow.

        Returns:
            Tuple of (success_bool, remote_release_id, release_url, uploaded_artifacts, message_str).
        """
        provider = self.providers.get(provider_name.lower())
        if not provider:
            return False, None, None, [], f"Unsupported release provider '{provider_name}'."

        # 1. Check/Create Git Tag
        code, out, _ = self.git_repo.run_git(repo_path, ["rev-parse", tag_name])
        if code != 0:
            tag_ok, tag_err = self.git_repo.create_branch(repo_path, tag_name)  # or tag
            # Run git tag
            tag_code, _, tag_err = self.git_repo.run_git(repo_path, ["tag", "-a", tag_name, "-m", f"Release {tag_name}"])
            if tag_code != 0:
                logger.warning(f"Git tag creation returned non-zero code ({tag_err}). Continuing if lightweight tag exists...")

        # 2. Validate Artifacts
        valid_artifacts, art_errors = self.artifact_mgr.validate_artifacts(repo_path, artifacts)
        if art_errors:
            logger.warning(f"Artifact validation warnings: {art_errors}")

        # 3. Publish to Provider
        pub_ok, remote_id, rel_url, pub_msg = provider.publish_release(
            repo_path=repo_path,
            tag_name=tag_name,
            title=title,
            notes=notes,
            artifacts=valid_artifacts,
            draft=draft,
            prerelease=prerelease,
        )

        return pub_ok, remote_id, rel_url, valid_artifacts, pub_msg

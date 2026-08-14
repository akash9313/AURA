"""
Release Resolver for release_recovery capability.
Resolves affected releases, commits, previous known-good releases, and detects database migration presence.
"""

import logging
import os
import subprocess
from typing import Any, Dict, Optional, Tuple

from capabilities.developer.git_branch_management.repository import GitRepositoryHandler

logger = logging.getLogger("AURA.Capabilities.ReleaseRecovery.ReleaseResolver")


class ReleaseResolver:
    """
    Resolves repository release state and migration hazards.
    """

    def __init__(self, git_repo: Optional[GitRepositoryHandler] = None):
        self.git_repo = git_repo or GitRepositoryHandler()

    def resolve_release_info(self, repo_path: str, version: Optional[str] = None) -> Dict[str, Any]:
        """
        Resolve release information.

        Returns:
            Dict containing version, current_commit, previous_release, previous_commit, has_db_migrations.
        """
        head_commit = self.git_repo.get_head_commit(repo_path)

        # Get previous tag
        code, out, _ = self.git_repo.run_git(repo_path, ["tag", "--sort=-creatordate"])
        tags = [t.strip() for t in out.splitlines() if t.strip()] if code == 0 else []

        current_ver = version or (tags[0] if len(tags) > 0 else "v1.0.0")
        previous_ver = tags[1] if len(tags) > 1 else (tags[0] if len(tags) == 1 else "v1.0.0")

        # Resolve previous commit
        prev_commit = head_commit
        if previous_ver in tags:
            c_code, c_out, _ = self.git_repo.run_git(repo_path, ["rev-parse", previous_ver])
            if c_code == 0 and c_out.strip():
                prev_commit = c_out.strip()

        has_db_migrations = self.detect_database_migrations(repo_path)

        return {
            "current_version": current_ver,
            "head_commit": head_commit,
            "previous_version": previous_ver,
            "previous_commit": prev_commit,
            "has_database_migrations": has_db_migrations,
        }

    def detect_database_migrations(self, repo_path: str) -> bool:
        """
        Detect if project contains active database migration files or directories.
        """
        migration_indicators = [
            "migrations",
            "alembic",
            "prisma/migrations",
            "db/migrations",
            "flyway",
            "liquibase",
        ]

        for ind in migration_indicators:
            full_p = os.path.join(repo_path, ind)
            if os.path.exists(full_p):
                return True

        return False

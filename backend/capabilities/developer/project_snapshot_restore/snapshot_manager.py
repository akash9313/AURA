"""
Snapshot Manager for project_snapshot_restore capability.
Coordinates snapshot creation across Git repositories and filesystem storage.
"""

import logging
import os
import subprocess
from typing import Optional

from capabilities.developer.project_snapshot_restore.configuration import SnapshotConfig
from capabilities.developer.project_snapshot_restore.models import SnapshotManifest
from capabilities.developer.project_snapshot_restore.snapshot_store import SnapshotStore

logger = logging.getLogger("AURA.Capabilities.Snapshot.SnapshotManager")


class SnapshotManager:
    """
    Manages creation of project checkpoints.
    """

    def __init__(self, config: SnapshotConfig = None):
        self.config = config or SnapshotConfig()
        self.store = SnapshotStore(config=self.config)

    def create_snapshot(self, root_path: str, snapshot_id: Optional[str] = None) -> SnapshotManifest:
        """
        Create snapshot of project.

        Returns:
            SnapshotManifest object.
        """
        root_path = os.path.abspath(root_path)

        # Check if Git repo
        is_git = os.path.exists(os.path.join(root_path, ".git"))
        git_ref = None

        if is_git:
            try:
                res = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root_path, capture_output=True, text=True)
                if res.returncode == 0:
                    git_ref = res.stdout.strip()
            except Exception:
                pass

        manifest = self.store.create_filesystem_snapshot(root_path, snapshot_id=snapshot_id)
        if git_ref:
            manifest.git_reference = git_ref
            manifest.snapshot_type = "git_checkpoint"

        return manifest

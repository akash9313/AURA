"""
Restore Manager for project_snapshot_restore capability.
Executes safe or forced project restorations with pre-restore recovery rollback checkpoints.
"""

import logging
import os
import shutil
import time
from typing import Dict, List, Tuple

from capabilities.developer.project_snapshot_restore.configuration import SnapshotConfig
from capabilities.developer.project_snapshot_restore.models import SnapshotManifest
from capabilities.developer.project_snapshot_restore.snapshot_store import SnapshotStore

logger = logging.getLogger("AURA.Capabilities.Snapshot.RestoreManager")


class RestoreManager:
    """
    Manages project restoration from snapshots.
    """

    def __init__(self, config: SnapshotConfig = None):
        self.config = config or SnapshotConfig()
        self.store = SnapshotStore(config=self.config)

    def restore_snapshot(
        self,
        root_path: str,
        snapshot_manifest: SnapshotManifest,
        restore_mode: str = "safe_restore",
        force: bool = False,
    ) -> Tuple[List[str], List[str], str]:
        """
        Restore files from snapshot.

        Returns:
            Tuple of (restored_files_list, skipped_files_list, status_str).
        """
        root_path = os.path.abspath(root_path)
        snap_id = snapshot_manifest.snapshot_id

        store_dir = os.path.join(root_path, self.config.snapshot_dir_name, snap_id, "files")
        if not os.path.exists(store_dir):
            store_dir = os.path.join(root_path, self.config.snapshot_dir_name, snap_id)

        if not os.path.exists(store_dir):
            logger.error(f"Snapshot directory missing for ID '{snap_id}'")
            return [], [], "FAILED"

        # 1. Create Pre-Restore Rollback Snapshot for emergency recovery
        try:
            self.store.create_filesystem_snapshot(root_path, snapshot_id=f"pre_restore_{int(time.time())}")
        except Exception as e:
            logger.warning(f"Failed to create pre-restore rollback checkpoint: {e}")

        restored_files: List[str] = []
        skipped_files: List[str] = []

        # 2. Copy snapshot files back into project root
        for rel_p, snap_hash in snapshot_manifest.file_manifest.items():
            src_f = os.path.join(store_dir, rel_p)
            dest_f = os.path.join(root_path, rel_p)

            # Security check: Ensure dest_f is within root_path
            real_dest = os.path.realpath(dest_f)
            if not real_dest.startswith(root_path):
                logger.warning(f"Skipping restore for path escaping root: '{rel_p}'")
                skipped_files.append(rel_p)
                continue

            if os.path.exists(src_f):
                os.makedirs(os.path.dirname(dest_f), exist_ok=True)
                shutil.copy2(src_f, dest_f)
                restored_files.append(rel_p)
            else:
                skipped_files.append(rel_p)

        logger.info(f"Restored {len(restored_files)} files from snapshot '{snap_id}' to '{root_path}'")
        return restored_files, skipped_files, "RESTORED"

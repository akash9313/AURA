"""
Conflict Detector for project_snapshot_restore capability.
Compares current project workspace state against snapshot manifest to detect modified, created, deleted, and conflicting files.
"""

import logging
from typing import Any, Dict, List, Tuple

from capabilities.developer.project_snapshot_restore.models import SnapshotManifest

logger = logging.getLogger("AURA.Capabilities.Snapshot.ConflictDetector")


class ConflictDetector:
    """
    Detects restoration conflicts without mutating files.
    """

    def detect_conflicts(
        self,
        current_manifest: Dict[str, str],
        snapshot_manifest: SnapshotManifest,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, List[str]]]:
        """
        Compare current manifest against snapshot manifest.

        Returns:
            Tuple of (conflicts_list, state_summary_dict).
        """
        snap_files = snapshot_manifest.file_manifest
        conflicts: List[Dict[str, Any]] = []

        modified: List[str] = []
        created: List[str] = []
        deleted: List[str] = []
        unchanged: List[str] = []

        # Check files in current workspace
        for path, curr_hash in current_manifest.items():
            if path in snap_files:
                if curr_hash == snap_files[path]:
                    unchanged.append(path)
                else:
                    modified.append(path)
                    conflicts.append({
                        "file": path,
                        "conflict_type": "MODIFIED_SINCE_SNAPSHOT",
                        "description": "File has uncommitted or newer changes since snapshot creation.",
                    })
            else:
                created.append(path)
                conflicts.append({
                    "file": path,
                    "conflict_type": "CREATED_SINCE_SNAPSHOT",
                    "description": "File was created after snapshot was taken.",
                })

        # Check deleted files
        for path in snap_files:
            if path not in current_manifest:
                deleted.append(path)
                conflicts.append({
                    "file": path,
                    "conflict_type": "DELETED_SINCE_SNAPSHOT",
                    "description": "File existed in snapshot but was deleted from workspace.",
                })

        state_summary = {
            "modified": modified,
            "created": created,
            "deleted": deleted,
            "unchanged": unchanged,
        }

        logger.info(f"Conflict Detection resolved {len(conflicts)} conflicts (modified={len(modified)}, created={len(created)}, deleted={len(deleted)})")
        return conflicts, state_summary

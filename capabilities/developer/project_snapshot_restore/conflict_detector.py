import logging
from typing import Any, Dict, List, Tuple

from capabilities.developer.project_snapshot_restore.models import SnapshotManifest

logger = logging.getLogger("AURA.Capabilities.Snapshot.ConflictDetector")


class ConflictDetector:
    def detect_conflicts(
        self,
        current_manifest: Dict[str, str],
        snapshot_manifest: SnapshotManifest,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, List[str]]]:
        snap_files = snapshot_manifest.file_manifest
        conflicts: List[Dict[str, Any]] = []

        modified: List[str] = []
        created: List[str] = []
        deleted: List[str] = []
        unchanged: List[str] = []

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

        return conflicts, state_summary

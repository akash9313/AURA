import logging
from typing import Any, Dict, Optional, Tuple

from capabilities.developer.project_snapshot_restore.service import ProjectSnapshotRestoreService

logger = logging.getLogger("AURA.Capabilities.ReleaseRecovery.SnapshotRecovery")


class SnapshotRecoveryHandler:
    def __init__(self, snapshot_service: Optional[ProjectSnapshotRestoreService] = None):
        self.snapshot_service = snapshot_service or ProjectSnapshotRestoreService()

    async def restore_snapshot(self, repo_path: str, snapshot_id: Optional[str] = None) -> Tuple[bool, Dict[str, Any], str]:
        res = await self.snapshot_service.execute_restore_snapshot({
            "project_path": repo_path,
            "snapshot_id": snapshot_id,
            "operation": "restore",
        })

        if res.status == "completed":
            return True, res.to_dict(), "Successfully restored project state from snapshot."
        else:
            return False, res.to_dict(), f"Snapshot restoration failed: {res.error}"

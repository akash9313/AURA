import logging
from typing import Any, Dict, Optional, Tuple

from capabilities.developer.project_snapshot_restore.service import ProjectSnapshotRestoreService

logger = logging.getLogger("AURA.Capabilities.FixLoop.RollbackManager")


class RollbackManager:
    def __init__(self, memory_service: Any = None):
        self.snapshot_service = ProjectSnapshotRestoreService(memory_service=memory_service)

    async def rollback_attempt(
        self,
        root_path: str,
        snapshot_id: str,
        reason: str,
    ) -> Tuple[bool, Dict[str, Any]]:
        restore_res = await self.snapshot_service.execute_snapshot_action({
            "action": "restore",
            "project_path": root_path,
            "snapshot_id": snapshot_id,
            "restore_mode": "force_restore",
            "force": True,
        })

        is_success = restore_res.status == "completed" and restore_res.verification_status == "RESTORED"
        return is_success, restore_res.to_dict()

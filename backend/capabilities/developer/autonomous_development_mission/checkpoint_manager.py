"""
Checkpoint Manager for autonomous_development_mission capability.
Manages recovery snapshots and integrates with MissionMemory for checkpoint persistence.
"""

import logging
from typing import Any, Dict, Optional, Tuple

from capabilities.developer.project_snapshot_restore.service import ProjectSnapshotRestoreService

logger = logging.getLogger("AURA.Capabilities.Mission.CheckpointManager")


class CheckpointManager:
    """
    Manages snapshots and persists mission progress.
    """

    def __init__(self, memory_service: Any = None):
        self.memory_service = memory_service
        self.snapshot_service = ProjectSnapshotRestoreService(memory_service=memory_service)

    async def create_checkpoint(self, root_path: str, mission_id: str, current_step: str) -> str:
        """
        Create recovery snapshot and persist checkpoint.

        Returns:
            Snapshot ID string.
        """
        snap_res = await self.snapshot_service.execute_snapshot_action({
            "action": "create",
            "project_path": root_path,
        })
        snapshot_id = snap_res.snapshot_id

        if self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Mission Checkpoint: {mission_id} at {current_step}",
                    goal=root_path,
                    status="checkpoint_created",
                    capability_usage=["project_snapshot_restore"],
                    verification_evidence={"snapshot_id": snapshot_id, "step": current_step},
                )
            except Exception as e:
                logger.warning(f"Failed to record checkpoint in Mission Memory: {e}")

        logger.info(f"Checkpoint created for mission '{mission_id}' at step '{current_step}': snapshot_id='{snapshot_id}'")
        return snapshot_id

    async def rollback_to_checkpoint(self, root_path: str, snapshot_id: str, reason: str) -> bool:
        """
        Rollback project to snapshot checkpoint.

        Returns:
            Success boolean.
        """
        logger.warning(f"Rolling back mission project '{root_path}' to snapshot '{snapshot_id}' due to: {reason}")
        restore_res = await self.snapshot_service.execute_snapshot_action({
            "action": "restore",
            "project_path": root_path,
            "snapshot_id": snapshot_id,
            "restore_mode": "force_restore",
            "force": True,
        })
        return restore_res.status == "completed"

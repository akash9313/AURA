"""
ProjectSnapshotRestoreCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for project_snapshot_restore.
"""

from typing import Any, Dict, Optional

from capabilities.developer.project_snapshot_restore.configuration import SnapshotConfig
from capabilities.developer.project_snapshot_restore.models import SnapshotResult
from capabilities.developer.project_snapshot_restore.service import ProjectSnapshotRestoreService


class ProjectSnapshotRestoreCapability:
    """
    Capability handler wrapping ProjectSnapshotRestoreService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[SnapshotConfig] = None,
        memory_service: Any = None,
    ):
        self.service = ProjectSnapshotRestoreService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> SnapshotResult:
        """
        Execute project_snapshot_restore capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    action ("create", "restore", "inspect"), project_path, snapshot_id, restore_mode, force.

        Returns:
            SnapshotResult payload.
        """
        return await self.service.execute_snapshot_action(inputs)

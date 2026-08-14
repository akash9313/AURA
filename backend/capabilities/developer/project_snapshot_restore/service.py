"""
project_snapshot_restore Service Implementation.
Orchestrates read-only project snapshot creation, conflict detection, safe & forced restorations,
empirical verifications, and Mission Memory recording.
Strictly conservative: NO DATA-LOSS-BY-SURPRISE!
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, Optional

from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams
from capabilities.developer.project_snapshot_restore.configuration import SnapshotConfig
from capabilities.developer.project_snapshot_restore.conflict_detector import ConflictDetector
from capabilities.developer.project_snapshot_restore.events import SnapshotEvent
from capabilities.developer.project_snapshot_restore.models import SnapshotInputParams, SnapshotManifest, SnapshotResult
from capabilities.developer.project_snapshot_restore.project_state import ProjectStateInspector
from capabilities.developer.project_snapshot_restore.restore_manager import RestoreManager
from capabilities.developer.project_snapshot_restore.snapshot_manager import SnapshotManager
from capabilities.developer.project_snapshot_restore.snapshot_store import SnapshotStore
from capabilities.developer.project_snapshot_restore.verifier import SnapshotVerifier

logger = logging.getLogger("AURA.Capabilities.Snapshot.Service")


class ProjectSnapshotRestoreService:
    """
    Service executing project_snapshot_restore capability workflow.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[SnapshotConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or SnapshotConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.state_inspector = ProjectStateInspector(config=self.config)
        self.store = SnapshotStore(config=self.config)
        self.manager = SnapshotManager(config=self.config)
        self.conflict_detector = ConflictDetector()
        self.restore_manager = RestoreManager(config=self.config)
        self.verifier = SnapshotVerifier()

    async def execute_snapshot_action(self, inputs: Dict[str, Any]) -> SnapshotResult:
        """
        Execute snapshot action (create, restore, inspect).

        Args:
            inputs: Parameter dictionary.

        Returns:
            SnapshotResult payload.
        """
        start_time = time.time()
        params = SnapshotInputParams.from_dict(inputs)
        logger.info(f"Starting project_snapshot_restore (action='{params.action}') for inputs: {inputs}...")
        self._publish_event(SnapshotEvent.CAPABILITY_STARTED, {"inputs": inputs})

        # 1. Resolve Project Directory
        if params.project_path and os.path.exists(params.project_path):
            root_path = os.path.abspath(params.project_path)
            meta, candidates = None, []
        else:
            open_params = OpenProjectInputParams(project_name=params.project_path, absolute_path=params.project_path)
            meta, candidates = self.locator.locate_project(open_params)
            root_path = meta.root_path if meta else os.getcwd()
            root_path = os.path.abspath(root_path)

        if not os.path.isdir(root_path):
            err_msg = f"Project path '{root_path}' does not exist!"
            logger.error(err_msg)
            self._publish_event(SnapshotEvent.CAPABILITY_FAILED, {"error": err_msg})
            return SnapshotResult(
                project_path=root_path,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        # 2. Route Action: CREATE
        if params.action == "create":
            return await self._handle_create(root_path, params, start_time)

        # 3. Route Action: RESTORE
        elif params.action == "restore":
            return await self._handle_restore(root_path, params, start_time)

        # 4. Route Action: INSPECT
        else:
            return await self._handle_inspect(root_path, params, start_time)

    async def _handle_create(self, root_path: str, params: SnapshotInputParams, start_time: float) -> SnapshotResult:
        self._publish_event(SnapshotEvent.SNAPSHOT_ANALYSIS_STARTED, {"path": root_path})

        manifest = self.manager.create_snapshot(root_path, snapshot_id=params.snapshot_id)
        self._publish_event(SnapshotEvent.SNAPSHOT_CREATED, manifest.to_dict())

        total_duration = time.time() - start_time

        result = SnapshotResult(
            snapshot_id=manifest.snapshot_id,
            project_path=root_path,
            snapshot_type=manifest.snapshot_type,
            creation_time=manifest.creation_time,
            file_count=len(manifest.file_manifest),
            snapshot_size=manifest.total_size,
            git_reference=manifest.git_reference,
            verification_status="RESTORED",
            execution_duration=total_duration,
            status="completed",
        )

        if self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Create snapshot for {os.path.basename(root_path)}",
                    goal=root_path,
                    status=result.status,
                    capability_usage=["project_snapshot_restore"],
                    verification_evidence=manifest.to_dict(),
                )
            except Exception as e:
                logger.warning(f"Failed to record snapshot in Mission Memory: {e}")

        self._publish_event(SnapshotEvent.CAPABILITY_COMPLETED, result.to_dict())
        return result

    async def _handle_restore(self, root_path: str, params: SnapshotInputParams, start_time: float) -> SnapshotResult:
        self._publish_event(SnapshotEvent.RESTORE_ANALYSIS_STARTED, {"path": root_path, "snapshot_id": params.snapshot_id})

        snapshot_id = params.snapshot_id
        if not snapshot_id:
            # Find latest snapshot in project
            snap_dir = os.path.join(root_path, self.config.snapshot_dir_name)
            if os.path.exists(snap_dir):
                snaps = sorted(os.listdir(snap_dir), reverse=True)
                if snaps:
                    snapshot_id = snaps[0]

        if not snapshot_id:
            err_msg = "No snapshot ID provided or found for restoration!"
            self._publish_event(SnapshotEvent.CAPABILITY_FAILED, {"error": err_msg})
            return SnapshotResult(
                project_path=root_path,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        manifest = self.store.load_manifest(root_path, snapshot_id)
        if not manifest:
            err_msg = f"Snapshot '{snapshot_id}' manifest could not be loaded!"
            self._publish_event(SnapshotEvent.CAPABILITY_FAILED, {"error": err_msg})
            return SnapshotResult(
                project_path=root_path,
                snapshot_id=snapshot_id,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        curr_manifest, _ = self.state_inspector.inspect_state(root_path)
        conflicts, state_summary = self.conflict_detector.detect_conflicts(curr_manifest, manifest)

        if conflicts:
            self._publish_event(SnapshotEvent.RESTORE_CONFLICT_DETECTED, {"conflicts": conflicts})

        # Check Preview Mode
        if params.restore_mode == "preview":
            return SnapshotResult(
                snapshot_id=manifest.snapshot_id,
                project_path=root_path,
                snapshot_type=manifest.snapshot_type,
                creation_time=manifest.creation_time,
                file_count=len(manifest.file_manifest),
                snapshot_size=manifest.total_size,
                current_state=state_summary,
                conflicts=conflicts,
                verification_status="CONFLICT" if conflicts else "RESTORED",
                execution_duration=time.time() - start_time,
                status="completed",
            )

        # Safe Restore Conflict Guard
        if params.restore_mode == "safe_restore" and conflicts and not params.force:
            self._publish_event(SnapshotEvent.RESTORE_CONFIRMATION_REQUIRED, {"conflicts": conflicts})
            return SnapshotResult(
                snapshot_id=manifest.snapshot_id,
                project_path=root_path,
                snapshot_type=manifest.snapshot_type,
                creation_time=manifest.creation_time,
                file_count=len(manifest.file_manifest),
                snapshot_size=manifest.total_size,
                current_state=state_summary,
                conflicts=conflicts,
                verification_status="CONFLICT",
                execution_duration=time.time() - start_time,
                status="conflict",
                error=f"Uncommitted or newer changes detected since snapshot creation ({len(conflicts)} conflicts). Set force=True or confirm restore.",
            )

        # Perform Restoration
        self._publish_event(SnapshotEvent.RESTORE_STARTED, {"snapshot_id": manifest.snapshot_id})
        restored, skipped, proc_status = self.restore_manager.restore_snapshot(
            root_path=root_path,
            snapshot_manifest=manifest,
            restore_mode=params.restore_mode,
            force=params.force,
        )
        self._publish_event(SnapshotEvent.RESTORE_COMPLETED, {"restored_count": len(restored)})

        # Verify Restoration
        self._publish_event(SnapshotEvent.RESTORE_VERIFICATION_STARTED, {})
        is_verified, v_status, evidence = await self.verifier.verify_restoration(root_path, manifest, restored)

        if is_verified:
            self._publish_event(SnapshotEvent.RESTORE_VERIFIED, evidence)
        else:
            self._publish_event(SnapshotEvent.RESTORE_FAILED, evidence)

        total_duration = time.time() - start_time

        result = SnapshotResult(
            snapshot_id=manifest.snapshot_id,
            project_path=root_path,
            snapshot_type=manifest.snapshot_type,
            creation_time=manifest.creation_time,
            file_count=len(manifest.file_manifest),
            snapshot_size=manifest.total_size,
            git_reference=manifest.git_reference,
            current_state=state_summary,
            conflicts=conflicts,
            restored_files=restored,
            skipped_files=skipped,
            verification_status=v_status,
            execution_duration=total_duration,
            status="completed" if is_verified else "failed",
        )

        if is_verified and self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Restore snapshot {manifest.snapshot_id} for {os.path.basename(root_path)}",
                    goal=root_path,
                    status=result.status,
                    capability_usage=["project_snapshot_restore"],
                    verification_evidence=evidence,
                )
            except Exception:
                pass

        self._publish_event(SnapshotEvent.CAPABILITY_COMPLETED, result.to_dict())
        return result

    async def _handle_inspect(self, root_path: str, params: SnapshotInputParams, start_time: float) -> SnapshotResult:
        manifest = self.store.load_manifest(root_path, params.snapshot_id or "")
        if not manifest:
            err_msg = f"Snapshot '{params.snapshot_id}' not found!"
            return SnapshotResult(
                project_path=root_path,
                snapshot_id=params.snapshot_id or "",
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        return SnapshotResult(
            snapshot_id=manifest.snapshot_id,
            project_path=root_path,
            snapshot_type=manifest.snapshot_type,
            creation_time=manifest.creation_time,
            file_count=len(manifest.file_manifest),
            snapshot_size=manifest.total_size,
            git_reference=manifest.git_reference,
            verification_status="RESTORED",
            execution_duration=time.time() - start_time,
            status="completed",
        )

    def _publish_event(self, event: SnapshotEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish project_snapshot_restore event '{event.value}': {e}")

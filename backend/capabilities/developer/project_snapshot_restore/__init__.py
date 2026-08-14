"""
AURA `project_snapshot_restore` Capability Subsystem (`backend/capabilities/developer/project_snapshot_restore/`).
Provides safe git checkpoints and filesystem project snapshot creation, conflict detection, safe & forced project restoration,
empirical verification, and Mission Memory recording.
Strictly conservative: NO DATA-LOSS-BY-SURPRISE!
"""

from capabilities.developer.project_snapshot_restore.capability import ProjectSnapshotRestoreCapability
from capabilities.developer.project_snapshot_restore.configuration import SnapshotConfig
from capabilities.developer.project_snapshot_restore.conflict_detector import ConflictDetector
from capabilities.developer.project_snapshot_restore.events import SnapshotEvent
from capabilities.developer.project_snapshot_restore.models import SnapshotInputParams, SnapshotManifest, SnapshotResult
from capabilities.developer.project_snapshot_restore.project_state import ProjectStateInspector
from capabilities.developer.project_snapshot_restore.restore_manager import RestoreManager
from capabilities.developer.project_snapshot_restore.service import ProjectSnapshotRestoreService
from capabilities.developer.project_snapshot_restore.snapshot_manager import SnapshotManager
from capabilities.developer.project_snapshot_restore.snapshot_store import SnapshotStore
from capabilities.developer.project_snapshot_restore.verifier import SnapshotVerifier

__all__ = [
    "ProjectSnapshotRestoreCapability",
    "ProjectSnapshotRestoreService",
    "ProjectStateInspector",
    "SnapshotStore",
    "SnapshotManager",
    "ConflictDetector",
    "RestoreManager",
    "SnapshotVerifier",
    "SnapshotConfig",
    "SnapshotInputParams",
    "SnapshotManifest",
    "SnapshotResult",
    "SnapshotEvent",
]

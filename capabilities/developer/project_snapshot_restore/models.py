import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class SnapshotManifest:
    snapshot_id: str
    project_path: str
    creation_time: str
    snapshot_type: str
    git_reference: Optional[str] = None
    file_manifest: Dict[str, str] = field(default_factory=dict)
    total_size: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "snapshot_id": self.snapshot_id,
            "project_path": self.project_path,
            "creation_time": self.creation_time,
            "snapshot_type": self.snapshot_type,
            "git_reference": self.git_reference,
            "file_count": len(self.file_manifest),
            "total_size": self.total_size,
        }


@dataclass
class SnapshotInputParams:
    action: str = "create"
    project_path: Optional[str] = None
    snapshot_id: Optional[str] = None
    restore_mode: str = "safe_restore"
    force: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SnapshotInputParams":
        act = str(data.get("action") or "create").lower()
        if "restore" in act:
            act = "restore"
        elif "inspect" in act or "list" in act:
            act = "inspect"
        else:
            act = "create"

        return cls(
            action=act,
            project_path=data.get("project_path") or data.get("path") or data.get("directory"),
            snapshot_id=data.get("snapshot_id") or data.get("id"),
            restore_mode=str(data.get("restore_mode") or data.get("mode") or "safe_restore").lower(),
            force=bool(data.get("force", False)),
        )


@dataclass
class SnapshotResult:
    snapshot_id: str = ""
    project_path: str = ""
    snapshot_type: str = "filesystem_snapshot"
    creation_time: str = ""
    file_count: int = 0
    snapshot_size: int = 0
    git_reference: Optional[str] = None
    current_state: Dict[str, Any] = field(default_factory=dict)
    conflicts: List[Dict[str, Any]] = field(default_factory=list)
    restored_files: List[str] = field(default_factory=list)
    skipped_files: List[str] = field(default_factory=list)
    verification_status: str = "RESTORED"
    execution_duration: float = 0.0
    status: str = "completed"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "snapshot_id": self.snapshot_id,
            "project_path": self.project_path,
            "snapshot_type": self.snapshot_type,
            "creation_time": self.creation_time,
            "file_count": self.file_count,
            "snapshot_size": self.snapshot_size,
            "git_reference": self.git_reference,
            "current_state": self.current_state,
            "conflicts": self.conflicts,
            "restored_files": self.restored_files,
            "skipped_files": self.skipped_files,
            "verification_status": self.verification_status,
            "execution_duration": round(self.execution_duration, 3),
            "status": self.status,
            "error": self.error,
        }

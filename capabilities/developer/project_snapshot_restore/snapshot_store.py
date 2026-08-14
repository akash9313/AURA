import json
import logging
import os
import shutil
import time
import uuid
from typing import Dict, List, Optional, Tuple

from capabilities.developer.project_snapshot_restore.configuration import SnapshotConfig
from capabilities.developer.project_snapshot_restore.models import SnapshotManifest
from capabilities.developer.project_snapshot_restore.project_state import ProjectStateInspector

logger = logging.getLogger("AURA.Capabilities.Snapshot.SnapshotStore")


class SnapshotStore:
    def __init__(self, config: SnapshotConfig = None):
        self.config = config or SnapshotConfig()
        self.state_inspector = ProjectStateInspector(config=self.config)

    def create_filesystem_snapshot(self, root_path: str, snapshot_id: Optional[str] = None) -> SnapshotManifest:
        root_path = os.path.abspath(root_path)
        snap_id = snapshot_id or f"snap_{int(time.time())}_{uuid.uuid4().hex[:6]}"

        store_dir = os.path.join(root_path, self.config.snapshot_dir_name, snap_id)
        os.makedirs(store_dir, exist_ok=True)

        manifest_map, total_bytes = self.state_inspector.inspect_state(root_path)

        for rel_p in manifest_map:
            src_file = os.path.join(root_path, rel_p)
            dest_file = os.path.join(store_dir, "files", rel_p)
            os.makedirs(os.path.dirname(dest_file), exist_ok=True)
            shutil.copy2(src_file, dest_file)

        manifest = SnapshotManifest(
            snapshot_id=snap_id,
            project_path=root_path,
            creation_time=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            snapshot_type="filesystem_snapshot",
            file_manifest=manifest_map,
            total_size=total_bytes,
        )

        manifest_file = os.path.join(store_dir, "manifest.json")
        with open(manifest_file, "w", encoding="utf-8") as f:
            json.dump(manifest.to_dict(), f, indent=2)

        return manifest

    def load_manifest(self, root_path: str, snapshot_id: str) -> Optional[SnapshotManifest]:
        root_path = os.path.abspath(root_path)

        snap_dir = os.path.join(root_path, self.config.snapshot_dir_name, snapshot_id)
        manifest_file = os.path.join(snap_dir, "manifest.json")

        if not os.path.exists(manifest_file):
            snapshots_parent = os.path.join(root_path, self.config.snapshot_dir_name)
            if os.path.exists(snapshots_parent):
                for sid in os.listdir(snapshots_parent):
                    if sid == snapshot_id or sid.startswith(snapshot_id):
                        snap_dir = os.path.join(snapshots_parent, sid)
                        manifest_file = os.path.join(snap_dir, "manifest.json")
                        break

        if not os.path.exists(manifest_file):
            return None

        try:
            with open(manifest_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            files_dir = os.path.join(snap_dir, "files")
            file_manifest, size = self.state_inspector.inspect_state(files_dir)

            return SnapshotManifest(
                snapshot_id=data.get("snapshot_id", snapshot_id),
                project_path=root_path,
                creation_time=data.get("creation_time", ""),
                snapshot_type=data.get("snapshot_type", "filesystem_snapshot"),
                git_reference=data.get("git_reference"),
                file_manifest=file_manifest,
                total_size=size,
            )
        except Exception:
            return None

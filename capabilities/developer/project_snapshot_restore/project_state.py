import hashlib
import logging
import os
from typing import Dict, List, Tuple

from capabilities.developer.project_snapshot_restore.configuration import SnapshotConfig

logger = logging.getLogger("AURA.Capabilities.Snapshot.ProjectState")


class ProjectStateInspector:
    def __init__(self, config: SnapshotConfig = None):
        self.config = config or SnapshotConfig()

    def inspect_state(self, root_path: str) -> Tuple[Dict[str, str], int]:
        root_path = os.path.abspath(root_path)
        manifest: Dict[str, str] = {}
        total_bytes = 0

        for root, dirs, files in os.walk(root_path):
            dirs[:] = [d for d in dirs if d not in self.config.ignore_dirs]

            for f in files:
                full_path = os.path.join(root, f)

                real_path = os.path.realpath(full_path)
                if not real_path.startswith(root_path):
                    continue

                rel_path = os.path.relpath(full_path, root_path).replace("\\", "/")
                file_hash, size = self.compute_file_hash(full_path)
                if file_hash:
                    manifest[rel_path] = file_hash
                    total_bytes += size

        return manifest, total_bytes

    def compute_file_hash(self, file_path: str) -> Tuple[str, int]:
        try:
            hasher = hashlib.sha256()
            size = 0
            with open(file_path, "rb") as f:
                while chunk := f.read(65536):
                    hasher.update(chunk)
                    size += len(chunk)
            return hasher.hexdigest(), size
        except Exception:
            return "", 0

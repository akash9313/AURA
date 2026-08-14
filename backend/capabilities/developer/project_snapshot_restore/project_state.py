"""
Project State Inspector for project_snapshot_restore capability.
Scans project files, computes sha256 checksums, and enforces path traversal & symlink escape guards.
"""

import hashlib
import logging
import os
from typing import Dict, List, Tuple

from capabilities.developer.project_snapshot_restore.configuration import SnapshotConfig

logger = logging.getLogger("AURA.Capabilities.Snapshot.ProjectState")


class ProjectStateInspector:
    """
    Scans project workspace safely.
    """

    def __init__(self, config: SnapshotConfig = None):
        self.config = config or SnapshotConfig()

    def inspect_state(self, root_path: str) -> Tuple[Dict[str, str], int]:
        """
        Inspect project files and compute sha256 hashes.

        Returns:
            Tuple of (file_manifest_dict, total_bytes_int).
        """
        root_path = os.path.abspath(root_path)
        manifest: Dict[str, str] = {}
        total_bytes = 0

        for root, dirs, files in os.walk(root_path):
            dirs[:] = [d for d in dirs if d not in self.config.ignore_dirs]

            for f in files:
                full_path = os.path.join(root, f)

                # Check path traversal / outside escape
                real_path = os.path.realpath(full_path)
                if not real_path.startswith(root_path):
                    logger.warning(f"Skipping symlink/path escaping project root: '{full_path}' -> '{real_path}'")
                    continue

                rel_path = os.path.relpath(full_path, root_path).replace("\\", "/")
                file_hash, size = self.compute_file_hash(full_path)
                if file_hash:
                    manifest[rel_path] = file_hash
                    total_bytes += size

        return manifest, total_bytes

    def compute_file_hash(self, file_path: str) -> Tuple[str, int]:
        """
        Compute sha256 file hash and file size.
        """
        try:
            hasher = hashlib.sha256()
            size = 0
            with open(file_path, "rb") as f:
                while chunk := f.read(65536):
                    hasher.update(chunk)
                    size += len(chunk)
            return hasher.hexdigest(), size
        except Exception as e:
            logger.warning(f"Failed to compute hash for '{file_path}': {e}")
            return "", 0

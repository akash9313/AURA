"""
project_snapshot_restore Capability Configuration.
Defines snapshot directory storage limits, retention policies, and security settings.
"""

from dataclasses import dataclass, field


@dataclass
class SnapshotConfig:
    """Configuration parameters for project_snapshot_restore capability."""
    snapshot_dir_name: str = ".aura_snapshots"
    max_snapshots_per_project: int = 20
    hash_algorithm: str = "sha256"
    ignore_dirs: set = field(default_factory=lambda: {
        ".git", ".aura_snapshots", "node_modules", ".venv", "venv", "__pycache__", "build", "dist", ".next"
    })

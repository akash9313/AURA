from dataclasses import dataclass, field


@dataclass
class SnapshotConfig:
    snapshot_dir_name: str = ".aura_snapshots"
    max_snapshots_per_project: int = 20
    hash_algorithm: str = "sha256"
    ignore_dirs: set = field(default_factory=lambda: {
        ".git", ".aura_snapshots", "node_modules", ".venv", "venv", "__pycache__", "build", "dist", ".next"
    })

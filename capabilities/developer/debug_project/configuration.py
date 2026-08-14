from dataclasses import dataclass


@dataclass
class DebugProjectConfig:
    max_fix_retries: int = 3
    min_auto_confidence: float = 0.75
    create_git_checkpoint: bool = True
    backup_dir: str = ".aura_backups"
    reproduce_timeout_sec: float = 10.0
    test_timeout_sec: float = 15.0

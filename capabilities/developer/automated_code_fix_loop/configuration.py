from dataclasses import dataclass, field


@dataclass
class FixLoopConfig:
    max_attempts: int = 3
    max_execution_time: int = 300
    max_files_changed_per_attempt: int = 3
    max_total_files_changed: int = 10
    max_patch_size_bytes: int = 51200
    min_confidence_threshold: float = 0.70

from dataclasses import dataclass, field


@dataclass
class GitAnalysisConfig:
    max_diff_size_bytes: int = 1048576
    max_files_analyzed: int = 100
    max_execution_time: int = 30

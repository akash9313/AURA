"""
analyze_git_changes Capability Configuration.
Defines analysis limits, diff size limits, and security detection thresholds.
"""

from dataclasses import dataclass, field


@dataclass
class GitAnalysisConfig:
    """Configuration parameters for analyze_git_changes capability."""
    max_diff_size_bytes: int = 1048576  # 1 MB
    max_files_analyzed: int = 100
    max_execution_time: int = 30

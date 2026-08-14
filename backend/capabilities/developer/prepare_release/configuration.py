"""
prepare_release Capability Configuration.
Defines release preparation parameters and execution timeouts.
"""

from dataclasses import dataclass, field


@dataclass
class PrepareReleaseConfig:
    """Configuration parameters for prepare_release capability."""
    default_release_branch: str = "main"
    max_execution_time: int = 60

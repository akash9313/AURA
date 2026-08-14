"""
release_recovery Capability Configuration.
Defines default recovery strategies and execution timeouts.
"""

from dataclasses import dataclass, field


@dataclass
class ReleaseRecoveryConfig:
    """Configuration parameters for release_recovery capability."""
    default_strategy: str = "ROLLBACK_DEPLOYMENT"
    require_confirmation: bool = True
    max_execution_time: int = 60

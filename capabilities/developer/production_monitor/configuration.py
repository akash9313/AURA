"""
production_monitor Capability Configuration.
Provides default settings and thresholds for production health monitoring.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class ProductionMonitorConfig:
    """Configuration options for ProductionMonitor Capability."""
    default_timeout: float = 5.0
    default_interval: float = 10.0
    default_duration: float = 60.0
    default_failure_threshold: int = 3
    default_latency_threshold: float = 2000.0  # ms
    max_history_entries: int = 100
    max_response_bytes: int = 1048576  # 1MB response size limit
    consecutive_recovery_checks: int = 2
    sensitive_keywords: List[str] = field(
        default_factory=lambda: [
            "token",
            "bearer",
            "authorization",
            "secret",
            "password",
            "key",
            "access_key",
            "api_key",
            "private_key",
        ]
    )

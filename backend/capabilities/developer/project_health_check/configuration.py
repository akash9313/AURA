"""
project_health_check Capability Configuration.
Defines health scoring weights and threshold settings.
"""

from dataclasses import dataclass, field


@dataclass
class HealthCheckConfig:
    """Configuration parameters for project_health_check capability."""
    weight_critical: int = 25
    weight_high: int = 15
    weight_medium: int = 5
    weight_low: int = 2
    min_healthy_score: int = 80
    min_warnings_score: int = 60

"""
observability_dashboard Capability Configuration.
Provides configuration options, freshness thresholds, weighting algorithms, and redaction patterns for operational dashboard aggregation.
"""

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class ObservabilityDashboardConfig:
    """Configuration options for ObservabilityDashboard Capability."""
    freshness_threshold_seconds: float = 300.0  # 5 minutes
    max_timeline_items: int = 200
    max_attention_items: int = 50
    max_projects: int = 100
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
            "cookie",
            "session",
        ]
    )
    system_score_weights: Dict[str, float] = field(
        default_factory=lambda: {
            "production_incidents": 0.40,
            "production_monitor": 0.25,
            "health_check": 0.15,
            "test_suite": 0.10,
            "git_state": 0.10,
        }
    )

"""
incident_management Capability Configuration.
Provides configuration options, thresholds, escalation rules, and secret redaction patterns for incident management.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class IncidentManagementConfig:
    """Configuration options for IncidentManagement Capability."""
    max_stored_incidents: int = 500
    max_timeline_entries: int = 200
    max_evidence_bytes: int = 1048576  # 1MB
    consecutive_recovery_probes: int = 2
    auto_escalate_unacknowledged_seconds: float = 900.0  # 15 mins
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
    fingerprint_fields: List[str] = field(
        default_factory=lambda: [
            "project",
            "environment",
            "service",
            "endpoint",
            "failure_category",
            "error_class",
        ]
    )

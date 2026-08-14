"""
production_monitor Capability Events.
Published to EventBus during observation, probe checks, incident detection, recovery recommendation, and completion lifecycle.
"""

from enum import Enum


class ProductionMonitorEvent(Enum):
    """Event definitions for production_monitor capability."""
    CAPABILITY_STARTED = "capability_started"
    HEALTH_CHECK_PROBE = "health_check_probe"
    HEALTH_DEGRADED = "health_degraded"
    INCIDENT_DETECTED = "incident_detected"
    INCIDENT_RESOLVED = "incident_resolved"
    TEMPORAL_CORRELATION_DETECTED = "temporal_correlation_detected"
    RECOVERY_RECOMMENDED = "recovery_recommended"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

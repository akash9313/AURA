"""
incident_management Capability Events.
Published to EventBus during incident creation, investigation, evidence collection, severity escalation, recovery recommendation, resolution, and closure lifecycle.
"""

from enum import Enum


class IncidentManagementEvent(Enum):
    """Event definitions for incident_management capability."""
    CAPABILITY_STARTED = "capability_started"
    INCIDENT_DETECTED = "incident_detected"
    INCIDENT_CREATED = "incident_created"
    INCIDENT_UPDATED = "incident_updated"
    INCIDENT_ACKNOWLEDGED = "incident_acknowledged"
    INCIDENT_INVESTIGATION_STARTED = "incident_investigation_started"
    INCIDENT_EVIDENCE_COLLECTED = "incident_evidence_collected"
    INCIDENT_SEVERITY_CHANGED = "incident_severity_changed"
    INCIDENT_ESCALATED = "incident_escalated"
    INCIDENT_RECOVERY_RECOMMENDED = "incident_recovery_recommended"
    INCIDENT_RESOLUTION_STARTED = "incident_resolution_started"
    INCIDENT_RESOLUTION_VERIFIED = "incident_resolution_verified"
    INCIDENT_RESOLVED = "incident_resolved"
    INCIDENT_CLOSED = "incident_closed"
    INCIDENT_REOPENED = "incident_reopened"
    INCIDENT_FAILED = "incident_failed"
    CAPABILITY_COMPLETED = "capability_completed"

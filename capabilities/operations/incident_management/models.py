"""
incident_management Domain Models.
Defines IncidentStatus, IncidentSeverity, SupportedOperation, IncidentInputParams, IncidentModel, and IncidentManagementResult.
"""

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class IncidentStatus(Enum):
    """Supported lifecycle states for an incident."""
    DETECTED = "DETECTED"
    OPEN = "OPEN"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    INVESTIGATING = "INVESTIGATING"
    MITIGATING = "MITIGATING"
    MONITORING = "MONITORING"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"
    REOPENED = "REOPENED"
    CANCELLED = "CANCELLED"


class IncidentSeverity(Enum):
    """Configurable severity levels for production incidents."""
    SEV_1 = "SEV-1"  # Critical production outage or severe user impact
    SEV_2 = "SEV-2"  # Major production degradation
    SEV_3 = "SEV-3"  # Limited impact or degraded functionality
    SEV_4 = "SEV-4"  # Minor issue with minimal impact


class CorrelationLevel(Enum):
    """Explicit evidence correlation labels."""
    TEMPORAL_CORRELATION = "TEMPORAL_CORRELATION"
    STRONG_CORRELATION = "STRONG_CORRELATION"
    CONFIRMED_CAUSE = "CONFIRMED_CAUSE"


class RootCauseConfidence(Enum):
    """Root cause estimation confidence levels."""
    KNOWN = "KNOWN"
    LIKELY = "LIKELY"
    POSSIBLE = "POSSIBLE"
    UNKNOWN = "UNKNOWN"


class SupportedOperation(Enum):
    """Operations supported by incident_management capability."""
    CREATE_INCIDENT = "CREATE_INCIDENT"
    GET_INCIDENT = "GET_INCIDENT"
    LIST_INCIDENTS = "LIST_INCIDENTS"
    INVESTIGATE_INCIDENT = "INVESTIGATE_INCIDENT"
    UPDATE_INCIDENT = "UPDATE_INCIDENT"
    ACKNOWLEDGE_INCIDENT = "ACKNOWLEDGE_INCIDENT"
    RESOLVE_INCIDENT = "RESOLVE_INCIDENT"
    CLOSE_INCIDENT = "CLOSE_INCIDENT"
    REOPEN_INCIDENT = "REOPEN_INCIDENT"


@dataclass
class IncidentInputParams:
    """Input parameters for incident_management capability."""
    operation: str = "CREATE_INCIDENT"
    incident_id: Optional[str] = None
    project_path: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    source: str = "manual_report"
    environment: str = "production"
    deployment_id: Optional[str] = None
    release_version: Optional[str] = None
    commit_hash: Optional[str] = None
    severity: Optional[str] = None
    affected_endpoints: List[str] = field(default_factory=list)
    affected_services: List[str] = field(default_factory=list)
    symptoms: List[str] = field(default_factory=list)
    evidence_payload: Optional[Dict[str, Any]] = None
    acknowledged_by: Optional[str] = None
    acknowledge_reason: Optional[str] = None
    resolution_reason: Optional[str] = None
    close_reason: Optional[str] = None
    reopen_reason: Optional[str] = None
    manual_override: bool = False
    filters: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "IncidentInputParams":
        op = data.get("operation") or data.get("action") or "CREATE_INCIDENT"
        endpoints = data.get("affected_endpoints") or data.get("endpoints") or []
        if isinstance(endpoints, str):
            endpoints = [endpoints]

        services = data.get("affected_services") or data.get("services") or []
        if isinstance(services, str):
            services = [services]

        symptoms = data.get("symptoms") or []
        if isinstance(symptoms, str):
            symptoms = [symptoms]

        return cls(
            operation=str(op).upper(),
            incident_id=data.get("incident_id") or data.get("id"),
            project_path=data.get("project_path") or data.get("repository_path") or data.get("path") or data.get("directory"),
            title=data.get("title"),
            description=data.get("description"),
            source=data.get("source") or "manual_report",
            environment=data.get("environment") or "production",
            deployment_id=data.get("deployment_id"),
            release_version=data.get("release_version") or data.get("version"),
            commit_hash=data.get("commit_hash") or data.get("commit"),
            severity=data.get("severity"),
            affected_endpoints=[str(e) for e in endpoints],
            affected_services=[str(s) for s in services],
            symptoms=[str(s) for s in symptoms],
            evidence_payload=data.get("evidence_payload") or data.get("evidence"),
            acknowledged_by=data.get("acknowledged_by") or data.get("user"),
            acknowledge_reason=data.get("acknowledge_reason") or data.get("reason"),
            resolution_reason=data.get("resolution_reason"),
            close_reason=data.get("close_reason"),
            reopen_reason=data.get("reopen_reason"),
            manual_override=bool(data.get("manual_override", False)),
            filters=data.get("filters") or {},
        )


@dataclass
class IncidentModel:
    """Rich domain model representing a tracked production incident."""
    incident_id: str
    fingerprint: str
    title: str
    description: str
    status: str = "DETECTED"
    severity: str = "SEV-3"
    environment: str = "production"
    project: str = "unknown"
    deployment_id: Optional[str] = None
    release_version: Optional[str] = None
    commit_hash: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    acknowledged_at: Optional[float] = None
    acknowledged_by: Optional[str] = None
    investigation_started_at: Optional[float] = None
    resolved_at: Optional[float] = None
    closed_at: Optional[float] = None
    affected_services: List[str] = field(default_factory=list)
    affected_endpoints: List[str] = field(default_factory=list)
    symptoms: List[str] = field(default_factory=list)
    impact: Dict[str, Any] = field(default_factory=dict)
    evidence: List[Dict[str, Any]] = field(default_factory=list)
    timeline: List[Dict[str, Any]] = field(default_factory=list)
    suspected_causes: List[Dict[str, Any]] = field(default_factory=list)
    root_cause: Dict[str, Any] = field(default_factory=dict)
    root_cause_confidence: str = "UNKNOWN"
    recovery_actions: List[Dict[str, Any]] = field(default_factory=list)
    verification_results: Dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.8
    escalation_level: int = 0
    remaining_risks: List[str] = field(default_factory=list)
    recommended_followup: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "incident_id": self.incident_id,
            "fingerprint": self.fingerprint,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "severity": self.severity,
            "environment": self.environment,
            "project": self.project,
            "deployment_id": self.deployment_id,
            "release_version": self.release_version,
            "commit_hash": self.commit_hash,
            "created_at": self.created_at,
            "acknowledged_at": self.acknowledged_at,
            "acknowledged_by": self.acknowledged_by,
            "investigation_started_at": self.investigation_started_at,
            "resolved_at": self.resolved_at,
            "closed_at": self.closed_at,
            "affected_services": self.affected_services,
            "affected_endpoints": self.affected_endpoints,
            "symptoms": self.symptoms,
            "impact": self.impact,
            "evidence": self.evidence,
            "timeline": self.timeline,
            "suspected_causes": self.suspected_causes,
            "root_cause": self.root_cause,
            "root_cause_confidence": self.root_cause_confidence,
            "recovery_actions": self.recovery_actions,
            "verification_results": self.verification_results,
            "confidence": round(self.confidence, 2),
            "escalation_level": self.escalation_level,
            "remaining_risks": self.remaining_risks,
            "recommended_followup": self.recommended_followup,
        }


@dataclass
class IncidentManagementResult:
    """Structured execution result returned by incident_management capability."""
    incident_id: str = ""
    title: str = ""
    status: str = "OPEN"
    severity: str = "SEV-3"
    project: str = ""
    environment: str = "production"
    deployment_id: Optional[str] = None
    release_version: Optional[str] = None
    commit_hash: Optional[str] = None
    impact: Dict[str, Any] = field(default_factory=dict)
    symptoms: List[str] = field(default_factory=list)
    timeline: List[Dict[str, Any]] = field(default_factory=list)
    evidence: List[Dict[str, Any]] = field(default_factory=list)
    suspected_causes: List[Dict[str, Any]] = field(default_factory=list)
    root_cause: Dict[str, Any] = field(default_factory=dict)
    root_cause_confidence: str = "UNKNOWN"
    recommended_actions: List[Dict[str, Any]] = field(default_factory=list)
    verification_status: str = "NOT_VERIFIED"
    resolution_status: str = "UNRESOLVED"
    incidents_list: Optional[List[Dict[str, Any]]] = None
    execution_duration: float = 0.0
    execution_status: str = "completed"  # "completed", "failed"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        res = {
            "incident_id": self.incident_id,
            "title": self.title,
            "status": self.status,
            "severity": self.severity,
            "project": self.project,
            "environment": self.environment,
            "deployment_id": self.deployment_id,
            "release_version": self.release_version,
            "commit_hash": self.commit_hash,
            "impact": self.impact,
            "symptoms": self.symptoms,
            "timeline": self.timeline,
            "evidence": self.evidence,
            "suspected_causes": self.suspected_causes,
            "root_cause": self.root_cause,
            "root_cause_confidence": self.root_cause_confidence,
            "recommended_actions": self.recommended_actions,
            "verification_status": self.verification_status,
            "resolution_status": self.resolution_status,
            "execution_duration": round(self.execution_duration, 3),
            "status": self.execution_status,
            "error": self.error,
        }
        if self.incidents_list is not None:
            res["incidents"] = self.incidents_list
        return res

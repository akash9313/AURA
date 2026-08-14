"""
observability_dashboard Domain Models.
Defines DashboardScope, DashboardStatus, DataFreshness, SupportedOperation, AttentionPriority,
DashboardInputParams, and ObservabilityDashboardResult.
"""

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class DashboardScope(Enum):
    """Scope levels for dashboard aggregation."""
    SYSTEM = "SYSTEM"
    PROJECT = "PROJECT"
    ENVIRONMENT = "ENVIRONMENT"
    DEPLOYMENT = "DEPLOYMENT"
    RELEASE = "RELEASE"
    INCIDENT = "INCIDENT"


class DashboardStatus(Enum):
    """Normalized status values for operations and projects."""
    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    UNHEALTHY = "UNHEALTHY"
    CRITICAL = "CRITICAL"
    UNKNOWN = "UNKNOWN"
    STALE = "STALE"
    NOT_AVAILABLE = "NOT_AVAILABLE"


class DataFreshness(Enum):
    """Data freshness classifications."""
    FRESH = "FRESH"
    STALE = "STALE"
    UNKNOWN = "UNKNOWN"
    NOT_AVAILABLE = "NOT_AVAILABLE"


class AttentionPriority(Enum):
    """Priority levels for attention queue items."""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class CorrelationRelationship(Enum):
    """Relationship labels for timeline and subsystem correlations."""
    DIRECT_REFERENCE = "DIRECT_REFERENCE"
    TEMPORAL_CORRELATION = "TEMPORAL_CORRELATION"
    INFERRED_RELATIONSHIP = "INFERRED_RELATIONSHIP"
    UNKNOWN = "UNKNOWN"


class SupportedOperation(Enum):
    """Operations supported by observability_dashboard capability."""
    GET_OVERVIEW = "GET_OVERVIEW"
    GET_PROJECT = "GET_PROJECT"
    GET_DEPLOYMENTS = "GET_DEPLOYMENTS"
    GET_RELEASES = "GET_RELEASES"
    GET_INCIDENTS = "GET_INCIDENTS"
    GET_HEALTH = "GET_HEALTH"
    GET_TEST_STATUS = "GET_TEST_STATUS"
    GET_GIT_STATUS = "GET_GIT_STATUS"
    GET_ACTIVE_ALERTS = "GET_ACTIVE_ALERTS"
    GET_TIMELINE = "GET_TIMELINE"


@dataclass
class DashboardInputParams:
    """Input parameters for observability_dashboard capability."""
    operation: str = "GET_OVERVIEW"
    query: Optional[str] = None
    project_path: Optional[str] = None
    project_name: Optional[str] = None
    environment: str = "production"
    scope: str = "SYSTEM"
    deployment_id: Optional[str] = None
    release_version: Optional[str] = None
    incident_id: Optional[str] = None
    time_range: str = "current"  # "current", "last_hour", "today", "last_24h", "last_7d"
    filters: Dict[str, Any] = field(default_factory=dict)
    freshness_threshold_seconds: float = 300.0

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DashboardInputParams":
        op = data.get("operation") or data.get("action") or "GET_OVERVIEW"
        query_str = data.get("query") or data.get("search")

        # Translate natural queries if query string is passed
        if query_str and not data.get("operation"):
            q_lower = query_str.lower()
            if "incidents" in q_lower or "outage" in q_lower or "broken" in q_lower:
                op = "GET_INCIDENTS"
            elif "health" in q_lower:
                op = "GET_HEALTH"
            elif "deploy" in q_lower:
                op = "GET_DEPLOYMENTS"
            elif "test" in q_lower:
                op = "GET_TEST_STATUS"
            elif "release" in q_lower:
                op = "GET_RELEASES"
            elif "git" in q_lower or "changed" in q_lower or "commit" in q_lower:
                op = "GET_GIT_STATUS"
            elif "alert" in q_lower:
                op = "GET_ACTIVE_ALERTS"

        return cls(
            operation=str(op).upper(),
            query=query_str,
            project_path=data.get("project_path") or data.get("repository_path") or data.get("path") or data.get("directory"),
            project_name=data.get("project_name") or data.get("project"),
            environment=data.get("environment") or "production",
            scope=str(data.get("scope") or "SYSTEM").upper(),
            deployment_id=data.get("deployment_id"),
            release_version=data.get("release_version") or data.get("version"),
            incident_id=data.get("incident_id"),
            time_range=data.get("time_range") or "current",
            filters=data.get("filters") or {},
            freshness_threshold_seconds=float(data.get("freshness_threshold_seconds", 300.0)),
        )


@dataclass
class ObservabilityDashboardResult:
    """Structured result model returned by observability_dashboard capability."""
    dashboard_id: str = ""
    scope: str = "SYSTEM"
    query: Optional[str] = None
    projects: List[Dict[str, Any]] = field(default_factory=list)
    environments: List[Dict[str, Any]] = field(default_factory=list)
    deployments: List[Dict[str, Any]] = field(default_factory=list)
    releases: List[Dict[str, Any]] = field(default_factory=list)
    incidents: List[Dict[str, Any]] = field(default_factory=list)
    monitors: List[Dict[str, Any]] = field(default_factory=list)
    health: Dict[str, Any] = field(default_factory=dict)
    tests: Dict[str, Any] = field(default_factory=dict)
    git_status: Dict[str, Any] = field(default_factory=dict)
    alerts: List[Dict[str, Any]] = field(default_factory=list)
    attention_queue: List[Dict[str, Any]] = field(default_factory=list)
    timeline: List[Dict[str, Any]] = field(default_factory=list)
    system_status: str = "HEALTHY"
    system_score: float = 100.0
    data_freshness: Dict[str, Any] = field(default_factory=dict)
    generated_at: float = field(default_factory=time.time)
    execution_duration: float = 0.0
    status: str = "completed"  # "completed", "failed"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "dashboard_id": self.dashboard_id,
            "scope": self.scope,
            "query": self.query,
            "projects": self.projects,
            "environments": self.environments,
            "deployments": self.deployments,
            "releases": self.releases,
            "incidents": self.incidents,
            "monitors": self.monitors,
            "health": self.health,
            "tests": self.tests,
            "git_status": self.git_status,
            "alerts": self.alerts,
            "attention_queue": self.attention_queue,
            "timeline": self.timeline,
            "system_status": self.system_status,
            "system_score": round(self.system_score, 1),
            "data_freshness": self.data_freshness,
            "generated_at": round(self.generated_at, 2),
            "execution_duration": round(self.execution_duration, 3),
            "status": self.status,
            "error": self.error,
        }

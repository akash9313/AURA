"""
production_monitor Capability Domain Models.
Defines ProductionMonitorInputParams and ProductionMonitorResult.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ProductionMonitorInputParams:
    """Input parameters for production_monitor capability."""
    project_path: Optional[str] = None
    deployment_id: Optional[str] = None
    deployment_url: Optional[str] = None
    health_endpoint: Optional[str] = None
    environment: str = "production"
    monitoring_mode: str = "ONE_TIME"  # "ONE_TIME", "CONTINUOUS"
    interval: float = 10.0
    duration: float = 60.0
    failure_threshold: int = 3
    latency_threshold: float = 2000.0  # ms
    expected_status_codes: List[int] = field(default_factory=lambda: [200, 201, 204])
    expected_content: Optional[str] = None
    timeout: float = 5.0
    headers: Optional[Dict[str, str]] = None
    secret_redaction_patterns: Optional[List[str]] = None
    in_maintenance_window: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProductionMonitorInputParams":
        mode = data.get("monitoring_mode") or data.get("mode") or "ONE_TIME"
        codes = data.get("expected_status_codes") or [200, 201, 204]
        if isinstance(codes, int):
            codes = [codes]

        return cls(
            project_path=data.get("project_path") or data.get("repository_path") or data.get("path") or data.get("directory"),
            deployment_id=data.get("deployment_id"),
            deployment_url=data.get("deployment_url") or data.get("url") or data.get("target_url"),
            health_endpoint=data.get("health_endpoint") or data.get("endpoint"),
            environment=data.get("environment") or "production",
            monitoring_mode=str(mode).upper(),
            interval=float(data.get("interval", 10.0)),
            duration=float(data.get("duration", 60.0)),
            failure_threshold=int(data.get("failure_threshold", 3)),
            latency_threshold=float(data.get("latency_threshold", 2000.0)),
            expected_status_codes=[int(c) for c in codes],
            expected_content=data.get("expected_content"),
            timeout=float(data.get("timeout", 5.0)),
            headers=data.get("headers"),
            secret_redaction_patterns=data.get("secret_redaction_patterns"),
            in_maintenance_window=bool(data.get("in_maintenance_window", False)),
        )


@dataclass
class ProductionMonitorResult:
    """Structured execution result returned by production_monitor capability."""
    monitor_id: str = ""
    project_name: str = ""
    target_url: str = ""
    environment: str = "production"
    deployment_id: Optional[str] = None
    monitoring_mode: str = "ONE_TIME"
    checks_performed: int = 0
    healthy_checks: int = 0
    failed_checks: int = 0
    average_latency: float = 0.0
    maximum_latency: float = 0.0
    current_status: str = "HEALTHY"  # "HEALTHY", "DEGRADED", "UNHEALTHY", "TIMEOUT", "UNREACHABLE", "UNKNOWN", "IN_MAINTENANCE"
    incidents: List[Dict[str, Any]] = field(default_factory=list)
    active_incident: Optional[Dict[str, Any]] = None
    recovery_status: str = "NONE"  # "NONE", "INCIDENT_ACTIVE", "INCIDENT_RECOVERED"
    recovery_recommendation: Optional[Dict[str, Any]] = None
    check_history: List[Dict[str, Any]] = field(default_factory=list)
    temporal_correlation: Optional[Dict[str, Any]] = None
    execution_duration: float = 0.0
    status: str = "completed"  # "completed", "failed"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "monitor_id": self.monitor_id,
            "project_name": self.project_name,
            "target_url": self.target_url,
            "environment": self.environment,
            "deployment_id": self.deployment_id,
            "monitoring_mode": self.monitoring_mode,
            "checks_performed": self.checks_performed,
            "healthy_checks": self.healthy_checks,
            "failed_checks": self.failed_checks,
            "average_latency": round(self.average_latency, 2),
            "maximum_latency": round(self.maximum_latency, 2),
            "current_status": self.current_status,
            "incidents": self.incidents,
            "active_incident": self.active_incident,
            "recovery_status": self.recovery_status,
            "recovery_recommendation": self.recovery_recommendation,
            "check_history": self.check_history,
            "temporal_correlation": self.temporal_correlation,
            "execution_duration": round(self.execution_duration, 3),
            "status": self.status,
            "error": self.error,
        }

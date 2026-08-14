"""
production_monitor Incident Detector Engine.
Tracks probe execution state, calculates threshold breaches, classifies incident severity, and manages incident resolution lifecycle.
"""

import time
import uuid
from typing import Any, Dict, List, Optional


class IncidentDetector:
    """Detects, tracks, and resolves production health incidents."""

    def __init__(self, failure_threshold: int = 3, consecutive_recovery_checks: int = 2):
        self.failure_threshold = failure_threshold
        self.consecutive_recovery_checks = consecutive_recovery_checks

        self.consecutive_failures = 0
        self.consecutive_healthy = 0
        self.active_incident: Optional[Dict[str, Any]] = None
        self.incident_history: List[Dict[str, Any]] = []
        self.recovery_status = "NONE"

    def classify_severity(self, status: str, status_code: Optional[int], failure_count: int) -> str:
        """Determines incident severity level (INFO, WARNING, HIGH, CRITICAL)."""
        if status == "HEALTHY":
            return "INFO"
        elif status == "DEGRADED":
            return "WARNING"
        elif status_code and 500 <= status_code <= 599:
            return "CRITICAL" if failure_count >= self.failure_threshold * 2 else "HIGH"
        elif status in ("TIMEOUT", "UNREACHABLE"):
            return "CRITICAL" if failure_count >= self.failure_threshold else "HIGH"
        elif status == "UNHEALTHY":
            return "HIGH" if failure_count >= self.failure_threshold else "WARNING"
        return "WARNING"

    def process_check(self, check_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Processes a probe check and updates incident tracking state.
        Returns notification event status dict.
        """
        status = check_data.get("status", "HEALTHY")
        status_code = check_data.get("status_code")
        timestamp = check_data.get("timestamp", time.time())

        incident_triggered = False
        incident_resolved = False

        if status in ("UNHEALTHY", "TIMEOUT", "UNREACHABLE"):
            self.consecutive_failures += 1
            self.consecutive_healthy = 0
        elif status == "DEGRADED":
            self.consecutive_failures += 1
            self.consecutive_healthy = 0
        else:  # HEALTHY
            self.consecutive_healthy += 1
            self.consecutive_failures = 0

        # Trigger incident if threshold breached and no active incident
        if self.consecutive_failures >= self.failure_threshold and not self.active_incident:
            severity = self.classify_severity(status, status_code, self.consecutive_failures)
            self.active_incident = {
                "incident_id": f"inc-{uuid.uuid4().hex[:8]}",
                "start_time": timestamp,
                "end_time": None,
                "severity": severity,
                "initial_status": status,
                "status_code": status_code,
                "trigger_reason": check_data.get("details", "Failure threshold breached"),
                "failed_checks_count": self.consecutive_failures,
                "status": "ACTIVE",
            }
            self.incident_history.append(self.active_incident)
            self.recovery_status = "INCIDENT_ACTIVE"
            incident_triggered = True

        # Update active incident if already active
        elif self.active_incident:
            self.active_incident["failed_checks_count"] += (1 if status != "HEALTHY" else 0)
            new_sev = self.classify_severity(status, status_code, self.consecutive_failures)
            if new_sev == "CRITICAL" and self.active_incident["severity"] != "CRITICAL":
                self.active_incident["severity"] = "CRITICAL"

            # Check for resolution
            if self.consecutive_healthy >= self.consecutive_recovery_checks:
                self.active_incident["end_time"] = timestamp
                self.active_incident["duration"] = round(timestamp - self.active_incident["start_time"], 2)
                self.active_incident["status"] = "RESOLVED"
                incident_resolved = True
                self.active_incident = None
                self.recovery_status = "INCIDENT_RECOVERED"

        if self.active_incident:
            self.recovery_status = "INCIDENT_ACTIVE"

        return {
            "incident_triggered": incident_triggered,
            "incident_resolved": incident_resolved,
            "active_incident": self.active_incident,
            "incident_history": self.incident_history,
            "recovery_status": self.recovery_status,
            "consecutive_failures": self.consecutive_failures,
            "consecutive_healthy": self.consecutive_healthy,
        }

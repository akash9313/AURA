"""
incident_management Storage Subsystem.
Thread-safe in-memory incident store with fingerprint matching, filtering, capacity management, and optional disk persistence.
"""

import json
import os
import threading
from typing import Any, Dict, List, Optional

from capabilities.operations.incident_management.configuration import IncidentManagementConfig
from capabilities.operations.incident_management.models import IncidentModel


class IncidentStore:
    """Thread-safe store managing IncidentModel instances."""

    def __init__(self, config: Optional[IncidentManagementConfig] = None):
        self.config = config or IncidentManagementConfig()
        self._lock = threading.RLock()
        self._incidents: Dict[str, IncidentModel] = {}

    def save(self, incident: IncidentModel) -> None:
        """Saves or updates an incident model in the store."""
        with self._lock:
            self._incidents[incident.incident_id] = incident
            self._enforce_capacity()

    def get(self, incident_id: str) -> Optional[IncidentModel]:
        """Retrieves an incident by its ID."""
        with self._lock:
            return self._incidents.get(incident_id)

    def find_active_by_fingerprint(self, fingerprint: str) -> Optional[IncidentModel]:
        """
        Finds an active (non-closed, non-cancelled) incident matching the given fingerprint.
        """
        with self._lock:
            for inc in self._incidents.values():
                if inc.fingerprint == fingerprint and inc.status not in ("CLOSED", "RESOLVED", "CANCELLED"):
                    return inc
            return None

    def list_incidents(
        self,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 100,
    ) -> List[IncidentModel]:
        """
        Lists incidents matching optional filter criteria.
        """
        with self._lock:
            res = list(self._incidents.values())
            if not filters:
                res.sort(key=lambda x: x.created_at, reverse=True)
                return res[:limit]

            filtered = []
            for inc in res:
                match = True
                if "status" in filters and filters["status"]:
                    req_status = filters["status"]
                    if isinstance(req_status, str) and inc.status != req_status.upper():
                        match = False
                    elif isinstance(req_status, list) and inc.status not in [s.upper() for s in req_status]:
                        match = False
                if "severity" in filters and filters["severity"] and inc.severity != filters["severity"]:
                    match = False
                if "environment" in filters and filters["environment"] and inc.environment != filters["environment"]:
                    match = False
                if "project" in filters and filters["project"] and inc.project != filters["project"]:
                    match = False
                if "deployment_id" in filters and filters["deployment_id"] and inc.deployment_id != filters["deployment_id"]:
                    match = False

                if match:
                    filtered.append(inc)

            filtered.sort(key=lambda x: x.created_at, reverse=True)
            return filtered[:limit]

    def _enforce_capacity(self) -> None:
        """Evicts oldest closed/resolved incidents if max capacity is exceeded."""
        if len(self._incidents) <= self.config.max_stored_incidents:
            return

        sorted_incidents = sorted(self._incidents.values(), key=lambda x: x.created_at)
        for inc in sorted_incidents:
            if inc.status in ("CLOSED", "CANCELLED", "RESOLVED"):
                del self._incidents[inc.incident_id]
                if len(self._incidents) <= self.config.max_stored_incidents:
                    break

    def load_from_disk(self, project_path: str) -> None:
        """Loads persisted incidents from .aura/incidents.json if it exists."""
        if not project_path or not os.path.exists(project_path):
            return
        meta_file = os.path.join(project_path, ".aura", "incidents.json")
        if not os.path.exists(meta_file):
            return

        try:
            with open(meta_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    with self._lock:
                        for item in data:
                            inc = IncidentModel(
                                incident_id=item["incident_id"],
                                fingerprint=item.get("fingerprint", ""),
                                title=item.get("title", ""),
                                description=item.get("description", ""),
                                status=item.get("status", "OPEN"),
                                severity=item.get("severity", "SEV-3"),
                                environment=item.get("environment", "production"),
                                project=item.get("project", ""),
                                deployment_id=item.get("deployment_id"),
                                release_version=item.get("release_version"),
                                commit_hash=item.get("commit_hash"),
                                created_at=item.get("created_at", 0.0),
                                acknowledged_at=item.get("acknowledged_at"),
                                acknowledged_by=item.get("acknowledged_by"),
                                investigation_started_at=item.get("investigation_started_at"),
                                resolved_at=item.get("resolved_at"),
                                closed_at=item.get("closed_at"),
                                affected_services=item.get("affected_services", []),
                                affected_endpoints=item.get("affected_endpoints", []),
                                symptoms=item.get("symptoms", []),
                                impact=item.get("impact", {}),
                                evidence=item.get("evidence", []),
                                timeline=item.get("timeline", []),
                                suspected_causes=item.get("suspected_causes", []),
                                root_cause=item.get("root_cause", {}),
                                root_cause_confidence=item.get("root_cause_confidence", "UNKNOWN"),
                                recovery_actions=item.get("recovery_actions", []),
                                verification_results=item.get("verification_results", {}),
                                confidence=item.get("confidence", 0.8),
                                escalation_level=item.get("escalation_level", 0),
                            )
                            self._incidents[inc.incident_id] = inc
        except Exception:
            pass

    def save_to_disk(self, project_path: str) -> None:
        """Saves active/recent incidents to .aura/incidents.json for persistence."""
        if not project_path or not os.path.exists(project_path):
            return
        aura_dir = os.path.join(project_path, ".aura")
        os.makedirs(aura_dir, exist_ok=True)
        meta_file = os.path.join(aura_dir, "incidents.json")

        try:
            with self._lock:
                serialized = [inc.to_dict() for inc in self._incidents.values()]
            with open(meta_file, "w", encoding="utf-8") as f:
                json.dump(serialized, f, indent=2)
        except Exception:
            pass

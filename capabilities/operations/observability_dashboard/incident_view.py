"""
observability_dashboard Incident View Aggregator.
Aggregates incident management records without exposing sensitive evidence or raw secrets.
"""

import json
import os
import time
from typing import Any, Dict, List, Optional


class IncidentViewAggregator:
    """Aggregates incident records across workspace projects."""

    @staticmethod
    def get_incidents(
        project_path: Optional[str] = None,
        freshness_threshold: float = 300.0,
        provided_incidents: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Gathers and normalizes incident views with strict evidence privacy.
        """
        incidents: List[Dict[str, Any]] = []
        now = time.time()

        raw_list: List[Dict[str, Any]] = []
        if provided_incidents:
            raw_list.extend(provided_incidents)

        if project_path and os.path.exists(project_path):
            inc_meta = os.path.join(project_path, ".aura", "incidents.json")
            if os.path.exists(inc_meta):
                try:
                    with open(inc_meta, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    if isinstance(data, list):
                        raw_list.extend(data)
                except Exception:
                    pass

        seen_ids = set()
        for item in raw_list:
            inc_id = item.get("incident_id") or item.get("id")
            if not inc_id or inc_id in seen_ids:
                continue
            seen_ids.add(inc_id)

            created_at = item.get("created_at") or now
            last_updated = item.get("resolved_at") or item.get("acknowledged_at") or created_at
            duration = round(now - created_at, 1)

            age = now - last_updated
            freshness = "FRESH" if age <= freshness_threshold else "STALE"

            rec_actions = item.get("recommended_actions") or item.get("recovery_actions") or []
            first_rec = rec_actions[0].get("action") if rec_actions else "Investigate incident"

            incidents.append({
                "incident_id": inc_id,
                "title": item.get("title", "Production Incident"),
                "severity": item.get("severity", "SEV-3"),
                "status": item.get("status", "OPEN"),
                "project": item.get("project", "unknown"),
                "environment": item.get("environment", "production"),
                "affected_deployment": item.get("deployment_id"),
                "first_seen": created_at,
                "last_updated": last_updated,
                "duration_seconds": duration,
                "impact": item.get("impact", {}),
                "root_cause_confidence": item.get("root_cause_confidence", "UNKNOWN"),
                "recommended_action": first_rec,
                "freshness": freshness,
            })

        return incidents

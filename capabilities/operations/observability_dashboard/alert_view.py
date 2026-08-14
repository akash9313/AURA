"""
observability_dashboard Alert View Aggregator.
Aggregates active notifications and alert events without duplicating alert generation logic.
"""

import time
from typing import Any, Dict, List, Optional


class AlertViewAggregator:
    """Aggregates active alerts across notification channels."""

    @staticmethod
    def get_active_alerts(
        freshness_threshold: float = 300.0,
        provided_alerts: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Gathers active alerts.
        """
        alerts: List[Dict[str, Any]] = []
        now = time.time()

        if provided_alerts:
            for item in provided_alerts:
                ts = item.get("created_time") or item.get("timestamp") or now
                age = now - ts
                freshness = "FRESH" if age <= freshness_threshold else "STALE"
                alerts.append({
                    "alert_id": item.get("alert_id") or item.get("id", f"alt-{len(alerts)+1}"),
                    "severity": item.get("severity", "HIGH"),
                    "source": item.get("source", "notification_bus"),
                    "project": item.get("project", "production_app"),
                    "environment": item.get("environment", "production"),
                    "created_time": ts,
                    "status": item.get("status", "ACTIVE"),
                    "summary": item.get("summary") or item.get("message", "Active operational alert"),
                    "freshness": freshness,
                })

        return alerts

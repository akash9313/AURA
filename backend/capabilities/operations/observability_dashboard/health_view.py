"""
observability_dashboard Health View Aggregator.
Consumes project_health_check results without recomputing health scores independently.
"""

import json
import os
import time
from typing import Any, Dict, Optional


class HealthViewAggregator:
    """Aggregates project_health_check output views."""

    @staticmethod
    def get_health(
        project_path: Optional[str] = None,
        freshness_threshold: float = 300.0,
        provided_health: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Gathers health check findings from existing results.
        """
        now = time.time()

        if provided_health:
            ts = provided_health.get("timestamp") or provided_health.get("last_checked") or now
            age = now - ts
            freshness = "FRESH" if age <= freshness_threshold else "STALE"
            return {
                "health_score": provided_health.get("health_score", 100.0),
                "overall_status": provided_health.get("overall_status") or provided_health.get("status", "HEALTHY"),
                "critical_findings": provided_health.get("critical_findings", []),
                "warnings": provided_health.get("warnings", []),
                "last_checked": ts,
                "freshness": freshness,
            }

        if project_path and os.path.exists(project_path):
            health_meta = os.path.join(project_path, ".aura", "health.json")
            if os.path.exists(health_meta):
                try:
                    with open(health_meta, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    ts = data.get("timestamp") or data.get("last_checked") or now
                    age = now - ts
                    freshness = "FRESH" if age <= freshness_threshold else "STALE"
                    return {
                        "health_score": data.get("health_score", 100.0),
                        "overall_status": data.get("overall_status") or data.get("status", "HEALTHY"),
                        "critical_findings": data.get("critical_findings", []),
                        "warnings": data.get("warnings", []),
                        "last_checked": ts,
                        "freshness": freshness,
                    }
                except Exception:
                    pass

        return {
            "health_score": 100.0,
            "overall_status": "HEALTHY",
            "critical_findings": [],
            "warnings": [],
            "last_checked": now,
            "freshness": "NOT_AVAILABLE",
        }

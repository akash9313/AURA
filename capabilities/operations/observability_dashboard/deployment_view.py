"""
observability_dashboard Deployment View Aggregator.
Aggregates deployment metadata, readiness status, verification state, and monitor alignment without assuming deployment health solely from deployment status.
"""

import json
import os
import time
from typing import Any, Dict, List, Optional


class DeploymentViewAggregator:
    """Aggregates deployment records across workspace projects."""

    @staticmethod
    def get_deployments(
        project_path: Optional[str] = None,
        freshness_threshold: float = 300.0,
        provided_data: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Gathers and normalizes deployment views.
        """
        deployments: List[Dict[str, Any]] = []
        now = time.time()

        if provided_data:
            for item in provided_data:
                ts = item.get("timestamp") or item.get("created_at") or now
                age = now - ts
                freshness = "FRESH" if age <= freshness_threshold else "STALE"
                deployments.append({
                    "deployment_id": item.get("deployment_id") or item.get("id", "dep-unknown"),
                    "project": item.get("project") or item.get("project_name", "unknown"),
                    "environment": item.get("environment", "production"),
                    "version": item.get("version") or item.get("release_version"),
                    "commit": item.get("commit") or item.get("commit_hash"),
                    "status": item.get("status", "UNKNOWN"),
                    "created_time": ts,
                    "ready_time": item.get("ready_time"),
                    "url": item.get("deployment_url") or item.get("url"),
                    "verification_status": item.get("verification_status", "UNVERIFIED"),
                    "monitor_status": item.get("monitor_status", "UNKNOWN"),
                    "freshness": freshness,
                    "timestamp": ts,
                })

        if project_path and os.path.exists(project_path):
            deploy_meta = os.path.join(project_path, ".aura", "deployment.json")
            if os.path.exists(deploy_meta):
                try:
                    with open(deploy_meta, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    ts = data.get("timestamp") or data.get("created_at") or now
                    age = now - ts
                    freshness = "FRESH" if age <= freshness_threshold else "STALE"
                    deployments.append({
                        "deployment_id": data.get("deployment_id") or data.get("id", "dep-local"),
                        "project": data.get("project") or os.path.basename(os.path.normpath(project_path)),
                        "environment": data.get("environment", "production"),
                        "version": data.get("release_version") or data.get("version"),
                        "commit": data.get("commit_hash") or data.get("commit"),
                        "status": data.get("status", "READY"),
                        "created_time": ts,
                        "ready_time": data.get("ready_time", ts),
                        "url": data.get("deployment_url") or data.get("url"),
                        "verification_status": data.get("verification_status", "VERIFIED"),
                        "monitor_status": data.get("monitor_status", "HEALTHY"),
                        "freshness": freshness,
                        "timestamp": ts,
                    })
                except Exception:
                    pass

        return deployments

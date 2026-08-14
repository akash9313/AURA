"""
observability_dashboard Release View Aggregator.
Aggregates release candidates, version tags, publication status, and release health metrics.
"""

import json
import os
import time
from typing import Any, Dict, List, Optional


class ReleaseViewAggregator:
    """Aggregates release version records across workspace projects."""

    @staticmethod
    def get_releases(
        project_path: Optional[str] = None,
        freshness_threshold: float = 300.0,
        provided_data: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Gathers and normalizes release views.
        """
        releases: List[Dict[str, Any]] = []
        now = time.time()

        if provided_data:
            for item in provided_data:
                ts = item.get("timestamp") or item.get("created_at") or now
                age = now - ts
                freshness = "FRESH" if age <= freshness_threshold else "STALE"
                releases.append({
                    "release_version": item.get("release_version") or item.get("version", "v1.0.0"),
                    "release_type": item.get("release_type", "minor"),
                    "commit": item.get("commit_hash") or item.get("commit"),
                    "tag": item.get("tag") or item.get("version"),
                    "publication_status": item.get("publication_status") or item.get("status", "PUBLISHED"),
                    "release_url": item.get("release_url") or item.get("url"),
                    "release_health": item.get("release_health", "HEALTHY"),
                    "active_incidents": item.get("active_incidents", 0),
                    "verification_state": item.get("verification_state", "VERIFIED"),
                    "freshness": freshness,
                    "timestamp": ts,
                })

        if project_path and os.path.exists(project_path):
            rel_meta = os.path.join(project_path, ".aura", "release.json")
            if os.path.exists(rel_meta):
                try:
                    with open(rel_meta, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    ts = data.get("timestamp") or data.get("created_at") or now
                    age = now - ts
                    freshness = "FRESH" if age <= freshness_threshold else "STALE"
                    releases.append({
                        "release_version": data.get("release_version") or data.get("version", "v1.0.0"),
                        "release_type": data.get("release_type", "minor"),
                        "commit": data.get("commit_hash") or data.get("commit"),
                        "tag": data.get("tag") or data.get("version"),
                        "publication_status": data.get("publication_status", "PUBLISHED"),
                        "release_url": data.get("release_url") or data.get("url"),
                        "release_health": data.get("release_health", "HEALTHY"),
                        "active_incidents": data.get("active_incidents", 0),
                        "verification_state": data.get("verification_state", "VERIFIED"),
                        "freshness": freshness,
                        "timestamp": ts,
                    })
                except Exception:
                    pass

        return releases

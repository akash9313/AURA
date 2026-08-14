"""
incident_management Correlation Engine.
Correlates incident timing and symptoms with deployments, releases, commits, and diffs.
Explicitly distinguishes TEMPORAL_CORRELATION, STRONG_CORRELATION, and CONFIRMED_CAUSE.
"""

from typing import Any, Dict, List, Optional


class CorrelationEngine:
    """Correlates incidents with deployments, commits, and evidence without confusing correlation with causation."""

    @staticmethod
    def correlate(
        incident_time: float,
        deployment_id: Optional[str] = None,
        release_version: Optional[str] = None,
        commit_hash: Optional[str] = None,
        affected_endpoints: Optional[List[str]] = None,
        evidence: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Analyzes evidence and returns explicitly labeled correlation items.
        """
        correlations: List[Dict[str, Any]] = []

        commits_found = []
        git_diff_summary = ""
        monitoring_errors = []

        if evidence:
            for item in evidence:
                itype = item.get("type")
                details = item.get("details", {})
                if itype == "GIT_COMMIT_HISTORY" and isinstance(details, dict):
                    commits_found = details.get("recent_commits", [])
                elif itype == "GIT_DIFF_SUMMARY" and isinstance(details, dict):
                    git_diff_summary = details.get("stat", "")
                elif itype == "MONITORING_PAYLOAD" and isinstance(details, dict):
                    if "error" in details and details["error"]:
                        monitoring_errors.append(details["error"])

        # 1. Deployment / Release Correlation
        if deployment_id or release_version:
            correlations.append({
                "type": "DEPLOYMENT_CORRELATION",
                "label": "TEMPORAL_CORRELATION",
                "target_id": deployment_id or release_version,
                "confidence": 0.7,
                "summary": f"Incident timing correlates with deployment '{deployment_id or release_version}'. Temporal proximity observed.",
            })

        # 2. Git Commit Correlation
        if commits_found:
            latest_commit = commits_found[0]
            c_hash = latest_commit.get("hash", "")[:7]
            c_msg = latest_commit.get("message", "")
            c_time = latest_commit.get("timestamp", 0)

            time_diff = incident_time - c_time if c_time > 0 else 9999
            if 0 <= time_diff <= 1800:  # Within 30 minutes
                label = "TEMPORAL_CORRELATION"

                # Check if commit message or diff mentions affected endpoints
                endpoint_match = False
                if affected_endpoints and git_diff_summary:
                    for ep in affected_endpoints:
                        clean_ep = ep.strip("/").split("/")[0]
                        if clean_ep and clean_ep in git_diff_summary.lower():
                            endpoint_match = True
                            break

                if endpoint_match:
                    label = "STRONG_CORRELATION"

                correlations.append({
                    "type": "COMMIT_CORRELATION",
                    "label": label,
                    "target_id": c_hash,
                    "commit_message": c_msg,
                    "time_delta_seconds": round(time_diff, 1),
                    "confidence": 0.85 if label == "STRONG_CORRELATION" else 0.65,
                    "summary": f"Incident occurred {round(time_diff / 60.0, 1)}m after commit '{c_hash}' ({c_msg}). Label: {label}.",
                })

        return correlations

"""
incident_management Fingerprinting & Detector.
Computes deterministic incident fingerprints and auto-generates structured incident titles.
"""

import hashlib
import re
from typing import List, Optional


class IncidentDetector:
    """Computes deterministic incident fingerprints and synthesizes human-readable titles."""

    @staticmethod
    def generate_fingerprint(
        project: str,
        environment: str = "production",
        service: Optional[str] = None,
        endpoint: Optional[str] = None,
        failure_category: Optional[str] = None,
        error_class: Optional[str] = None,
        deployment_id: Optional[str] = None,
    ) -> str:
        """
        Calculates a deterministic fingerprint hash from stable incident attributes.
        Explicitly excludes dynamic timestamps, secrets, response bodies, and dynamic identifiers.
        """
        clean_proj = (project or "unknown").strip().lower()
        clean_env = (environment or "production").strip().lower()
        clean_svc = (service or "default").strip().lower()

        # Sanitize endpoint (remove query params & dynamic trailing UUIDs/numeric IDs)
        clean_endpoint = "all"
        if endpoint:
            ep = endpoint.split("?")[0].strip().lower()
            ep = re.sub(r"/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", "/:id", ep)
            ep = re.sub(r"/\d+", "/:id", ep)
            clean_endpoint = ep

        clean_cat = (failure_category or "general_failure").strip().lower()
        clean_err = (error_class or "unhandled_exception").strip().lower()
        clean_dep = (deployment_id or "none").strip().lower()

        raw_key = f"{clean_proj}|{clean_env}|{clean_svc}|{clean_endpoint}|{clean_cat}|{clean_err}|{clean_dep}"
        return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()[:16]

    @staticmethod
    def synthesize_title(
        severity: str,
        environment: str,
        symptoms: List[str],
        affected_endpoints: List[str],
        project: str,
    ) -> str:
        """Generates a concise, structured title for an incident."""
        env_str = environment.capitalize()
        ep_str = affected_endpoints[0] if affected_endpoints else "service"
        sym_str = symptoms[0] if symptoms else "Failure detected"

        return f"[{severity}] {env_str} Issue in {project} ({ep_str}): {sym_str}"

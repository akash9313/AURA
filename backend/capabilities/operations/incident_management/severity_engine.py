"""
incident_management Severity Engine.
Determines initial severity (SEV-1, SEV-2, SEV-3, SEV-4) and manages escalation rules.
"""

from typing import Any, Dict, List, Optional


class SeverityEngine:
    """Evaluates and escalates incident severity levels based on multidimensional impact analysis."""

    SEVERITY_HIERARCHY = ["SEV-4", "SEV-3", "SEV-2", "SEV-1"]

    @classmethod
    def evaluate(
        cls,
        environment: str = "production",
        symptoms: Optional[List[str]] = None,
        affected_endpoints: Optional[List[str]] = None,
        impact_data: Optional[Dict[str, Any]] = None,
        requested_severity: Optional[str] = None,
    ) -> str:
        """
        Calculates severity level considering environment, availability, error rate, and symptoms.
        Explicitly refrains from relying solely on HTTP status code.
        """
        if requested_severity:
            req_upper = requested_severity.upper().replace("SEV_", "SEV-")
            if req_upper in cls.SEVERITY_HIERARCHY:
                return req_upper

        is_prod = environment.lower() == "production"

        if impact_data and isinstance(impact_data, dict):
            avail = impact_data.get("availability_percentage")
            err_rate = impact_data.get("error_rate_percentage")
            latency = impact_data.get("average_latency_ms")

            if is_prod:
                if avail is not None and avail == 0.0:
                    return "SEV-1"
                if err_rate is not None and err_rate >= 50.0:
                    return "SEV-1"
                if err_rate is not None and err_rate >= 20.0:
                    return "SEV-2"
                if latency is not None and latency >= 3000.0:
                    return "SEV-2"
                if err_rate is not None and err_rate > 0.0:
                    return "SEV-3"
            else:  # Non-production (staging/dev)
                if err_rate is not None and err_rate >= 50.0:
                    return "SEV-2"
                return "SEV-4"

        # Symptom text matching
        symptom_text = " ".join(symptoms or []).lower()
        if "outage" in symptom_text or "crash" in symptom_text or "down" in symptom_text:
            return "SEV-1" if is_prod else "SEV-2"
        if "degraded" in symptom_text or "latency" in symptom_text or "slow" in symptom_text:
            return "SEV-2" if is_prod else "SEV-3"

        return "SEV-3" if is_prod else "SEV-4"

    @classmethod
    def escalate(cls, current_severity: str) -> str:
        """Escalates severity to the next higher level."""
        cur = current_severity.upper().replace("SEV_", "SEV-")
        if cur in cls.SEVERITY_HIERARCHY:
            idx = cls.SEVERITY_HIERARCHY.index(cur)
            if idx < len(cls.SEVERITY_HIERARCHY) - 1:
                return cls.SEVERITY_HIERARCHY[idx + 1]
        return cur

"""
incident_management Impact Analyzer.
Evaluates availability, error rate, latency, affected endpoints, and duration.
Returns IMPACT_UNKNOWN if impact data is missing or unverified.
"""

import time
from typing import Any, Dict, List, Optional


class ImpactAnalyzer:
    """Analyzes production incident impact on availability, error rates, and endpoints."""

    @staticmethod
    def analyze(
        environment: str = "production",
        symptoms: Optional[List[str]] = None,
        affected_endpoints: Optional[List[str]] = None,
        evidence: Optional[List[Dict[str, Any]]] = None,
        start_time: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Calculates impact metrics based on verified evidence data.
        Returns IMPACT_UNKNOWN if insufficient concrete evidence is available.
        """
        now = time.time()
        duration_seconds = round(now - (start_time or now), 1)

        availability = None
        error_rate = None
        average_latency_ms = None
        evidence_found = False

        if evidence:
            for item in evidence:
                details = item.get("details", {})
                if isinstance(details, dict):
                    if "checks_performed" in details and details["checks_performed"] > 0:
                        evidence_found = True
                        performed = details["checks_performed"]
                        failed = details.get("failed_checks", 0)
                        healthy = details.get("healthy_checks", performed - failed)
                        availability = round((healthy / performed) * 100.0, 2)
                        error_rate = round((failed / performed) * 100.0, 2)
                        if "average_latency" in details:
                            average_latency_ms = details["average_latency"]

        if not evidence_found and not symptoms and not affected_endpoints:
            return {
                "impact_status": "IMPACT_UNKNOWN",
                "environment": environment,
                "duration_seconds": duration_seconds,
                "summary": "Insufficient empirical evidence available to assess incident impact.",
            }

        impact_summary = []
        if availability is not None:
            impact_summary.append(f"Availability: {availability}%")
        if error_rate is not None:
            impact_summary.append(f"Error Rate: {error_rate}%")
        if average_latency_ms is not None:
            impact_summary.append(f"Avg Latency: {average_latency_ms}ms")
        if affected_endpoints:
            impact_summary.append(f"Endpoints: {', '.join(affected_endpoints)}")

        return {
            "impact_status": "ASSESSED" if evidence_found else "PARTIAL",
            "environment": environment,
            "availability_percentage": availability,
            "error_rate_percentage": error_rate,
            "average_latency_ms": average_latency_ms,
            "affected_endpoints": affected_endpoints or [],
            "duration_seconds": duration_seconds,
            "summary": " | ".join(impact_summary) if impact_summary else "Impact partially assessed from reported symptoms.",
        }

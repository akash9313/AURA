"""
production_monitor Health Evaluation Engine.
Evaluates probe results against status codes, latency thresholds, and content assertions to determine health status.
"""

from typing import Any, Dict, List, Optional

from capabilities.developer.production_monitor.provider import ProbeResult


class HealthChecker:
    """Evaluates probe execution results into standardized health statuses."""

    @staticmethod
    def evaluate_probe(
        probe: ProbeResult,
        expected_status_codes: Optional[List[int]] = None,
        latency_threshold: float = 2000.0,
        expected_content: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Classifies probe result into HEALTHY, DEGRADED, UNHEALTHY, TIMEOUT, or UNREACHABLE.
        """
        valid_codes = expected_status_codes or [200, 201, 204]

        status = "HEALTHY"
        details = "Probe returned valid status code and expected latency."

        if probe.status_code is not None:
            if probe.status_code not in valid_codes:
                status = "UNHEALTHY"
                details = f"HTTP status code {probe.status_code} not in expected set {valid_codes}."
            elif expected_content and expected_content not in probe.body:
                status = "UNHEALTHY"
                details = f"Expected content substring '{expected_content}' was not found in response body."
            elif probe.latency_ms > latency_threshold:
                status = "DEGRADED"
                details = f"Latency {probe.latency_ms:.1f}ms exceeded latency threshold {latency_threshold}ms."
        elif probe.error:
            err_lower = probe.error.lower()
            if "timeout" in err_lower:
                status = "TIMEOUT"
                details = f"Probe timed out: {probe.error}"
            else:
                status = "UNREACHABLE"
                details = f"Probe failed to reach target: {probe.error}"
        else:
            status = "UNREACHABLE"
            details = "Probe received no HTTP response status code."

        return {
            "timestamp": probe.timestamp,
            "url": probe.url,
            "status_code": probe.status_code,
            "latency_ms": round(probe.latency_ms, 2),
            "status": status,
            "error": probe.error,
            "details": details,
        }

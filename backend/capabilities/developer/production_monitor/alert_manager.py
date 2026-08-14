"""
production_monitor Alert Manager.
Handles alert deduplication, EventBus notification publishing, and alert tracking history.
"""

import logging
from typing import Any, Dict, List, Optional

from capabilities.developer.production_monitor.events import ProductionMonitorEvent

logger = logging.getLogger("AURA.ProductionMonitor.AlertManager")


class AlertManager:
    """Manages alert deduplication and EventBus event broadcasting."""

    def __init__(self, bus: Optional[Any] = None):
        self.bus = bus
        self.sent_alerts: List[Dict[str, Any]] = []
        self.active_alert_ids: set = set()

    def _publish(self, event: ProductionMonitorEvent, payload: Dict[str, Any]) -> None:
        """Helper to safely publish to EventBus."""
        self.sent_alerts.append({
            "event": event.value,
            "payload": payload,
        })
        if self.bus and hasattr(self.bus, "publish"):
            try:
                self.bus.publish(event.value, payload)
            except Exception as e:
                logger.warning(f"Failed to publish event {event.value} to EventBus: {e}")

    def notify_probe(self, check_data: Dict[str, Any]) -> None:
        """Publishes probe execution event."""
        self._publish(ProductionMonitorEvent.HEALTH_CHECK_PROBE, check_data)

    def notify_degraded(self, target_url: str, latency_ms: float, details: str) -> None:
        """Publishes health degraded alert."""
        self._publish(ProductionMonitorEvent.HEALTH_DEGRADED, {
            "target_url": target_url,
            "latency_ms": latency_ms,
            "details": details,
        })

    def notify_incident_detected(self, incident: Dict[str, Any], target_url: str) -> None:
        """Publishes incident detected alert with deduplication guard."""
        inc_id = incident.get("incident_id")
        if inc_id in self.active_alert_ids:
            return  # Deduplicated

        self.active_alert_ids.add(inc_id)
        self._publish(ProductionMonitorEvent.INCIDENT_DETECTED, {
            "incident_id": inc_id,
            "target_url": target_url,
            "severity": incident.get("severity"),
            "trigger_reason": incident.get("trigger_reason"),
            "start_time": incident.get("start_time"),
        })

    def notify_incident_resolved(self, incident_id: str, target_url: str, duration: float) -> None:
        """Publishes incident resolved alert."""
        if incident_id in self.active_alert_ids:
            self.active_alert_ids.remove(incident_id)

        self._publish(ProductionMonitorEvent.INCIDENT_RESOLVED, {
            "incident_id": incident_id,
            "target_url": target_url,
            "duration": duration,
        })

    def notify_temporal_correlation(self, correlation_data: Dict[str, Any]) -> None:
        """Publishes temporal deployment correlation event."""
        self._publish(ProductionMonitorEvent.TEMPORAL_CORRELATION_DETECTED, correlation_data)

    def notify_recovery_recommended(self, recommendation: Dict[str, Any]) -> None:
        """Publishes structured recovery recommendation event."""
        self._publish(ProductionMonitorEvent.RECOVERY_RECOMMENDED, recommendation)

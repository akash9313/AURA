"""
incident_management Timeline Builder.
Constructs and maintains a chronological timeline of incident events without inferring causation from temporal ordering.
"""

import time
from typing import Any, Dict, List, Optional

from capabilities.operations.incident_management.configuration import IncidentManagementConfig


class TimelineBuilder:
    """Manages chronological timeline entries for an incident."""

    def __init__(self, config: Optional[IncidentManagementConfig] = None):
        self.config = config or IncidentManagementConfig()

    @staticmethod
    def format_timestamp(ts: float) -> str:
        """Formats a UNIX timestamp into HH:MM:SS format."""
        return time.strftime("%H:%M:%S", time.localtime(ts))

    def add_entry(
        self,
        timeline: List[Dict[str, Any]],
        event_type: str,
        summary: str,
        details: Optional[Dict[str, Any]] = None,
        source: str = "system",
        timestamp: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        """
        Adds a new entry to the incident timeline in chronological order.
        """
        ts = timestamp or time.time()
        entry = {
            "timestamp": ts,
            "formatted_time": self.format_timestamp(ts),
            "event_type": event_type,
            "summary": summary,
            "details": details or {},
            "source": source,
        }

        timeline.append(entry)
        timeline.sort(key=lambda x: x["timestamp"])

        # Enforce max entries cap
        if len(timeline) > self.config.max_timeline_entries:
            timeline = timeline[-self.config.max_timeline_entries:]

        return timeline

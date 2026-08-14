"""
production_monitor Provider Interface.
Defines abstract MonitoringProvider and ProbeResult data structure.
"""

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Optional


@dataclass
class ProbeResult:
    """Result of an individual HTTP probe check."""
    url: str
    status_code: Optional[int] = None
    latency_ms: float = 0.0
    headers: Dict[str, str] = field(default_factory=dict)
    body: str = ""
    error: Optional[str] = None
    timestamp: float = field(default_factory=time.time)


class MonitoringProvider(ABC):
    """Abstract interface for health probe execution providers."""

    @abstractmethod
    def probe(
        self,
        url: str,
        timeout: float = 5.0,
        headers: Optional[Dict[str, str]] = None,
    ) -> ProbeResult:
        """Executes a health check probe against the target URL."""
        pass

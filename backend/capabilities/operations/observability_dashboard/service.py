"""
observability_dashboard Service Implementation.
Master orchestrator for read-only operational dashboard aggregation, project registry inspection, system health scoring, and query translation.
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, List, Optional

from capabilities.operations.observability_dashboard.configuration import ObservabilityDashboardConfig
from capabilities.operations.observability_dashboard.dashboard_aggregator import DashboardAggregator
from capabilities.operations.observability_dashboard.events import ObservabilityDashboardEvent
from capabilities.operations.observability_dashboard.models import (
    DashboardInputParams,
    ObservabilityDashboardResult,
    SupportedOperation,
)

logger = logging.getLogger("AURA.Operations.ObservabilityDashboard")


class ObservabilityDashboardService:
    """Service layer for observability_dashboard capability."""

    def __init__(
        self,
        bus: Optional[Any] = None,
        config: Optional[ObservabilityDashboardConfig] = None,
        memory_service: Optional[Any] = None,
    ):
        self.bus = bus
        self.config = config or ObservabilityDashboardConfig()
        self.memory_service = memory_service
        self.aggregator = DashboardAggregator(self.config)

    def _publish(self, event: ObservabilityDashboardEvent, payload: Dict[str, Any]) -> None:
        """Helper to publish events safely to EventBus."""
        if self.bus and hasattr(self.bus, "publish"):
            try:
                self.bus.publish(event.value, payload)
            except Exception as e:
                logger.warning(f"Failed to publish event {event.value}: {e}")

    async def execute(self, params: DashboardInputParams) -> ObservabilityDashboardResult:
        """
        Executes operational dashboard aggregation in a strictly read-only manner.
        """
        start_time = time.time()
        self._publish(ObservabilityDashboardEvent.CAPABILITY_STARTED, {"operation": params.operation})
        self._publish(ObservabilityDashboardEvent.DASHBOARD_QUERY_STARTED, {
            "query": params.query,
            "operation": params.operation,
            "scope": params.scope,
        })

        try:
            # Aggregate dashboard state
            result = self.aggregator.aggregate(params)

            self._publish(ObservabilityDashboardEvent.DASHBOARD_DATA_COLLECTED, {
                "projects_count": len(result.projects),
                "deployments_count": len(result.deployments),
                "incidents_count": len(result.incidents),
            })
            self._publish(ObservabilityDashboardEvent.DASHBOARD_AGGREGATION_COMPLETED, {
                "system_status": result.system_status,
                "system_score": result.system_score,
            })
            self._publish(ObservabilityDashboardEvent.DASHBOARD_READY, {"dashboard_id": result.dashboard_id})

            result.execution_duration = time.time() - start_time
            self._publish(ObservabilityDashboardEvent.CAPABILITY_COMPLETED, result.to_dict())
            return result

        except Exception as e:
            exec_duration = time.time() - start_time
            logger.error(f"observability_dashboard capability failed: {e}", exc_info=True)
            res = ObservabilityDashboardResult(
                scope=params.scope,
                query=params.query,
                execution_duration=exec_duration,
                status="failed",
                error=str(e),
            )
            self._publish(ObservabilityDashboardEvent.CAPABILITY_FAILED, {"error": str(e)})
            return res

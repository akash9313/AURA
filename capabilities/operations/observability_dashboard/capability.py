"""
ObservabilityDashboardCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for observability_dashboard.
"""

from typing import Any, Dict, Optional

from capabilities.operations.observability_dashboard.configuration import ObservabilityDashboardConfig
from capabilities.operations.observability_dashboard.models import (
    DashboardInputParams,
    ObservabilityDashboardResult,
)
from capabilities.operations.observability_dashboard.service import ObservabilityDashboardService


class ObservabilityDashboardCapability:
    """
    Capability handler wrapping ObservabilityDashboardService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[ObservabilityDashboardConfig] = None,
        memory_service: Any = None,
    ):
        self.service = ObservabilityDashboardService(
            bus=bus,
            config=config,
            memory_service=memory_service,
        )

    async def execute(self, inputs: Dict[str, Any]) -> ObservabilityDashboardResult:
        """
        Executes observability_dashboard capability.

        Args:
            inputs: Parameter dictionary matching supported operations:
                    GET_OVERVIEW, GET_PROJECT, GET_DEPLOYMENTS, GET_RELEASES,
                    GET_INCIDENTS, GET_HEALTH, GET_TEST_STATUS, GET_GIT_STATUS,
                    GET_ACTIVE_ALERTS, GET_TIMELINE.

        Returns:
            ObservabilityDashboardResult payload.
        """
        params = DashboardInputParams.from_dict(inputs)
        return await self.service.execute(params)

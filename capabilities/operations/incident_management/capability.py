"""
IncidentManagementCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for incident_management.
"""

from typing import Any, Dict, Optional

from capabilities.operations.incident_management.configuration import IncidentManagementConfig
from capabilities.operations.incident_management.models import (
    IncidentInputParams,
    IncidentManagementResult,
)
from capabilities.operations.incident_management.service import IncidentManagementService


class IncidentManagementCapability:
    """
    Capability handler wrapping IncidentManagementService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[IncidentManagementConfig] = None,
        memory_service: Any = None,
    ):
        self.service = IncidentManagementService(
            bus=bus,
            config=config,
            memory_service=memory_service,
        )

    async def execute(self, inputs: Dict[str, Any]) -> IncidentManagementResult:
        """
        Executes incident_management capability.

        Args:
            inputs: Parameter dictionary matching supported operations:
                    CREATE_INCIDENT, GET_INCIDENT, LIST_INCIDENTS, INVESTIGATE_INCIDENT,
                    UPDATE_INCIDENT, ACKNOWLEDGE_INCIDENT, RESOLVE_INCIDENT, CLOSE_INCIDENT,
                    REOPEN_INCIDENT.

        Returns:
            IncidentManagementResult payload.
        """
        params = IncidentInputParams.from_dict(inputs)
        return await self.service.execute(params)

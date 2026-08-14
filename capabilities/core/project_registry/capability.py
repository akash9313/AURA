"""
ProjectRegistryCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for project_registry.
"""

from typing import Any, Dict, Optional

from core.project_registry.configuration import ProjectRegistryConfig
from core.project_registry.models import (
    ProjectRegistryInputParams,
    ProjectRegistryResult,
)
from core.project_registry.service import ProjectRegistryService


class ProjectRegistryCapability:
    """
    Capability handler wrapping ProjectRegistryService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[ProjectRegistryConfig] = None,
    ):
        self.service = ProjectRegistryService(
            bus=bus,
            config=config,
        )

    async def execute(self, inputs: Dict[str, Any]) -> ProjectRegistryResult:
        """
        Executes project_registry capability.

        Args:
            inputs: Parameter dictionary matching supported operations:
                    REGISTER_PROJECT, UNREGISTER_PROJECT, LIST_PROJECTS, GET_PROJECT,
                    UPDATE_PROJECT, SET_DEFAULT_PROJECT, GET_DEFAULT_PROJECT,
                    REGISTER_ENVIRONMENT, UPDATE_ENVIRONMENT, REMOVE_ENVIRONMENT,
                    LIST_ENVIRONMENTS, RESOLVE_PROJECT.

        Returns:
            ProjectRegistryResult payload.
        """
        params = ProjectRegistryInputParams.from_dict(inputs)
        return await self.service.execute(params)

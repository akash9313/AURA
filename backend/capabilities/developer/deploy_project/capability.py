"""
DeployProjectCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for deploy_project.
"""

from typing import Any, Dict, Optional

from capabilities.developer.deploy_project.configuration import DeployProjectConfig
from capabilities.developer.deploy_project.models import DeployProjectResult
from capabilities.developer.deploy_project.provider import DeploymentProvider
from capabilities.developer.deploy_project.service import DeployProjectService


class DeployProjectCapability:
    """
    Capability handler wrapping DeployProjectService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[DeployProjectConfig] = None,
        provider: Optional[DeploymentProvider] = None,
        memory_service: Any = None,
    ):
        self.service = DeployProjectService(bus=bus, config=config, provider=provider, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> DeployProjectResult:
        """
        Execute deploy_project capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    project_path, project_name, deployment_provider,
                    deployment_environment, target_project, custom_domain, auto_confirm.

        Returns:
            DeployProjectResult payload.
        """
        return await self.service.execute_deploy_project(inputs)

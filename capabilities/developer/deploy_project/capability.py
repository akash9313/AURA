from typing import Any, Dict, Optional

from capabilities.developer.deploy_project.configuration import DeployProjectConfig
from capabilities.developer.deploy_project.models import DeployProjectResult
from capabilities.developer.deploy_project.provider import DeploymentProvider
from capabilities.developer.deploy_project.service import DeployProjectService


class DeployProjectCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[DeployProjectConfig] = None,
        provider: Optional[DeploymentProvider] = None,
        memory_service: Any = None,
    ):
        self.service = DeployProjectService(bus=bus, config=config, provider=provider, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> DeployProjectResult:
        return await self.service.execute_deploy_project(inputs)

from typing import Any, Dict, Optional

from capabilities.developer.install_project_dependency.configuration import InstallDependencyConfig
from capabilities.developer.install_project_dependency.models import InstallDependencyResult
from capabilities.developer.install_project_dependency.service import InstallDependencyService


class InstallProjectDependencyCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[InstallDependencyConfig] = None,
        memory_service: Any = None,
    ):
        self.service = InstallDependencyService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> InstallDependencyResult:
        return await self.service.execute_install_dependency(inputs)

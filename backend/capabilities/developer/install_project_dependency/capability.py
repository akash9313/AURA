"""
InstallProjectDependencyCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for install_project_dependency.
"""

from typing import Any, Dict, Optional

from capabilities.developer.install_project_dependency.configuration import InstallDependencyConfig
from capabilities.developer.install_project_dependency.models import InstallDependencyResult
from capabilities.developer.install_project_dependency.service import InstallDependencyService


class InstallProjectDependencyCapability:
    """
    Capability handler wrapping InstallDependencyService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[InstallDependencyConfig] = None,
        memory_service: Any = None,
    ):
        self.service = InstallDependencyService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> InstallDependencyResult:
        """
        Execute install_project_dependency capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    package_name, package_version, project_path, project_name,
                    dependency_type, package_manager, is_dev_dependency, is_optional_dependency.

        Returns:
            InstallDependencyResult payload.
        """
        return await self.service.execute_install_dependency(inputs)

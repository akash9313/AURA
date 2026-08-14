"""
AuditProjectDependenciesCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for audit_project_dependencies.
"""

from typing import Any, Dict, Optional

from capabilities.developer.audit_project_dependencies.configuration import AuditDependencyConfig
from capabilities.developer.audit_project_dependencies.models import DependencyAuditResult
from capabilities.developer.audit_project_dependencies.service import AuditProjectDependenciesService


class AuditProjectDependenciesCapability:
    """
    Capability handler wrapping AuditProjectDependenciesService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[AuditDependencyConfig] = None,
        memory_service: Any = None,
    ):
        self.service = AuditProjectDependenciesService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> DependencyAuditResult:
        """
        Execute read-only audit_project_dependencies capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    project_path, include_dev, check_vulnerabilities.

        Returns:
            DependencyAuditResult payload.
        """
        return await self.service.execute_audit(inputs)

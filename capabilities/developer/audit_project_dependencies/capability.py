from typing import Any, Dict, Optional

from capabilities.developer.audit_project_dependencies.configuration import AuditDependencyConfig
from capabilities.developer.audit_project_dependencies.models import DependencyAuditResult
from capabilities.developer.audit_project_dependencies.service import AuditProjectDependenciesService


class AuditProjectDependenciesCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[AuditDependencyConfig] = None,
        memory_service: Any = None,
    ):
        self.service = AuditProjectDependenciesService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> DependencyAuditResult:
        return await self.service.execute_audit(inputs)

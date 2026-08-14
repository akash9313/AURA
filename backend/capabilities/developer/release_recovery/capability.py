"""
ReleaseRecoveryCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for release_recovery.
"""

from typing import Any, Dict, Optional

from capabilities.developer.release_recovery.configuration import ReleaseRecoveryConfig
from capabilities.developer.release_recovery.models import ReleaseRecoveryResult
from capabilities.developer.release_recovery.service import ReleaseRecoveryService


class ReleaseRecoveryCapability:
    """
    Capability handler wrapping ReleaseRecoveryService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[ReleaseRecoveryConfig] = None,
        memory_service: Any = None,
    ):
        self.service = ReleaseRecoveryService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> ReleaseRecoveryResult:
        """
        Execute release_recovery capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    project_path, release_id, version, commit_hash, deployment_id,
                    recovery_strategy, target_version, reason, require_confirmation.

        Returns:
            ReleaseRecoveryResult payload.
        """
        return await self.service.execute_release_recovery(inputs)

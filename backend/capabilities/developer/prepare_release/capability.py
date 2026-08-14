"""
PrepareReleaseCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for prepare_release.
"""

from typing import Any, Dict, Optional

from capabilities.developer.prepare_release.configuration import PrepareReleaseConfig
from capabilities.developer.prepare_release.models import ReleaseCandidateResult
from capabilities.developer.prepare_release.service import PrepareReleaseService


class PrepareReleaseCapability:
    """
    Capability handler wrapping PrepareReleaseService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[PrepareReleaseConfig] = None,
        memory_service: Any = None,
    ):
        self.service = PrepareReleaseService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> ReleaseCandidateResult:
        """
        Execute prepare_release capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    repository_path, version, release_type, branch, from_ref, to_ref, allow_warnings.

        Returns:
            ReleaseCandidateResult payload.
        """
        return await self.service.execute_prepare_release(inputs)

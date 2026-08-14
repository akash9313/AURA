"""
GenerateReleaseNotesCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for generate_release_notes.
"""

from typing import Any, Dict, Optional

from capabilities.developer.generate_release_notes.configuration import ReleaseNotesConfig
from capabilities.developer.generate_release_notes.models import ReleaseNotesResult
from capabilities.developer.generate_release_notes.service import GenerateReleaseNotesService


class GenerateReleaseNotesCapability:
    """
    Capability handler wrapping GenerateReleaseNotesService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[ReleaseNotesConfig] = None,
        memory_service: Any = None,
    ):
        self.service = GenerateReleaseNotesService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> ReleaseNotesResult:
        """
        Execute generate_release_notes capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    repository_path, from_ref, to_ref, tag, branch, commit_range, release_version,
                    output_format, output_path, include_breaking_changes, include_dependency_changes, include_security_changes, user_mode.

        Returns:
            ReleaseNotesResult payload.
        """
        return await self.service.execute_generate_notes(inputs)

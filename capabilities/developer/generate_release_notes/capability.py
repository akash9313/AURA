from typing import Any, Dict, Optional

from capabilities.developer.generate_release_notes.configuration import ReleaseNotesConfig
from capabilities.developer.generate_release_notes.models import ReleaseNotesResult
from capabilities.developer.generate_release_notes.service import GenerateReleaseNotesService


class GenerateReleaseNotesCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[ReleaseNotesConfig] = None,
        memory_service: Any = None,
    ):
        self.service = GenerateReleaseNotesService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> ReleaseNotesResult:
        return await self.service.execute_generate_notes(inputs)

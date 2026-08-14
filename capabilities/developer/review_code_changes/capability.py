from typing import Any, Dict, Optional

from capabilities.developer.review_code_changes.configuration import ReviewCodeConfig
from capabilities.developer.review_code_changes.models import ReviewCodeResult
from capabilities.developer.review_code_changes.service import ReviewCodeChangesService


class ReviewCodeChangesCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[ReviewCodeConfig] = None,
        memory_service: Any = None,
    ):
        self.service = ReviewCodeChangesService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> ReviewCodeResult:
        return await self.service.execute_review_code(inputs)

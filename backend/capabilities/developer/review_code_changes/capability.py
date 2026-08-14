"""
ReviewCodeChangesCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for review_code_changes.
"""

from typing import Any, Dict, Optional

from capabilities.developer.review_code_changes.configuration import ReviewCodeConfig
from capabilities.developer.review_code_changes.models import ReviewCodeResult
from capabilities.developer.review_code_changes.service import ReviewCodeChangesService


class ReviewCodeChangesCapability:
    """
    Capability handler wrapping ReviewCodeChangesService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[ReviewCodeConfig] = None,
        memory_service: Any = None,
    ):
        self.service = ReviewCodeChangesService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> ReviewCodeResult:
        """
        Execute read-only review_code_changes capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    project_path, repository_path, specific_files,
                    commit_hash, commit_range, review_scope, severity_threshold.

        Returns:
            ReviewCodeResult payload.
        """
        return await self.service.execute_review_code(inputs)

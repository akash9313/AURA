"""
AnalyzeGitChangesCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for analyze_git_changes.
"""

from typing import Any, Dict, Optional

from capabilities.developer.analyze_git_changes.configuration import GitAnalysisConfig
from capabilities.developer.analyze_git_changes.models import GitAnalysisResult
from capabilities.developer.analyze_git_changes.service import AnalyzeGitChangesService


class AnalyzeGitChangesCapability:
    """
    Capability handler wrapping AnalyzeGitChangesService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[GitAnalysisConfig] = None,
        memory_service: Any = None,
    ):
        self.service = AnalyzeGitChangesService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> GitAnalysisResult:
        """
        Execute analyze_git_changes capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    repository_path, analysis_scope, commit_range, base_branch, specific_files.

        Returns:
            GitAnalysisResult payload.
        """
        return await self.service.execute_analyze_changes(inputs)

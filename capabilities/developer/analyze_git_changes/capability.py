from typing import Any, Dict, Optional

from capabilities.developer.analyze_git_changes.configuration import GitAnalysisConfig
from capabilities.developer.analyze_git_changes.models import GitAnalysisResult
from capabilities.developer.analyze_git_changes.service import AnalyzeGitChangesService


class AnalyzeGitChangesCapability:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[GitAnalysisConfig] = None,
        memory_service: Any = None,
    ):
        self.service = AnalyzeGitChangesService(bus=bus, config=config, memory_service=memory_service)

    async def execute(self, inputs: Dict[str, Any]) -> GitAnalysisResult:
        return await self.service.execute_analyze_changes(inputs)

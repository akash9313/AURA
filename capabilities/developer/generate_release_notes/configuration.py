from dataclasses import dataclass, field


@dataclass
class ReleaseNotesConfig:
    max_commits_analyzed: int = 200
    default_format: str = "markdown"
    max_execution_time: int = 30

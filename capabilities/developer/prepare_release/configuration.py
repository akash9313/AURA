from dataclasses import dataclass, field


@dataclass
class PrepareReleaseConfig:
    default_release_branch: str = "main"
    max_execution_time: int = 60

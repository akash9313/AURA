from dataclasses import dataclass, field


@dataclass
class PublishReleaseConfig:
    default_provider: str = "github"
    tag_prefix: str = "v"
    max_execution_time: int = 60

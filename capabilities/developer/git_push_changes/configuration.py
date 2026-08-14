from dataclasses import dataclass


@dataclass
class GitPushConfig:
    default_remote: str = "origin"
    push_timeout_sec: float = 30.0
    allow_force_push: bool = False

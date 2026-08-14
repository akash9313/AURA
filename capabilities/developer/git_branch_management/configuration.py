from dataclasses import dataclass, field
from typing import Set


@dataclass
class GitBranchConfig:
    protected_branches: Set[str] = field(default_factory=lambda: {
        "main", "master", "develop", "production", "release"
    })
    max_execution_time: int = 30

"""
git_branch_management Capability Configuration.
Defines protected branch rules and execution timeouts.
"""

from dataclasses import dataclass, field
from typing import Set


@dataclass
class GitBranchConfig:
    """Configuration parameters for git_branch_management capability."""
    protected_branches: Set[str] = field(default_factory=lambda: {
        "main", "master", "develop", "production", "release"
    })
    max_execution_time: int = 30

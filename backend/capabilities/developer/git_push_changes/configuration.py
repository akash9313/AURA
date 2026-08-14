"""
git_push_changes Capability Configuration.
Configures push timeouts, default remote names, and safety restrictions.
"""

from dataclasses import dataclass


@dataclass
class GitPushConfig:
    """Configuration parameters for git_push_changes capability."""
    default_remote: str = "origin"
    push_timeout_sec: float = 30.0
    allow_force_push: bool = False  # Strictly False by policy

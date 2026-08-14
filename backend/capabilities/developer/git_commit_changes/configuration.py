"""
git_commit_changes Capability Configuration.
Configures sensitive file detection patterns, commit policies, and auto-message generation settings.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class GitCommitConfig:
    """Configuration parameters for git_commit_changes capability."""
    allow_auto_message: bool = True
    default_commit_policy: str = "confirm_on_sensitive"  # "automatic", "confirm_on_sensitive", "confirm_always"

    sensitive_file_patterns: List[str] = field(default_factory=lambda: [
        r"^\.env(\..+)?$",
        r".*credentials.*",
        r".*id_rsa.*",
        r".*\.pem$",
        r".*\.key$",
        r".*secrets\..*",
        r".*password.*",
        r".*private_key.*",
    ])

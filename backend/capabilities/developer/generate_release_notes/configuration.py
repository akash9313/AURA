"""
generate_release_notes Capability Configuration.
Defines release notes generation settings and limits.
"""

from dataclasses import dataclass, field


@dataclass
class ReleaseNotesConfig:
    """Configuration parameters for generate_release_notes capability."""
    max_commits_analyzed: int = 200
    default_format: str = "markdown"
    max_execution_time: int = 30

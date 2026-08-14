"""
publish_release Capability Configuration.
Defines default providers, tag prefixes, and execution timeouts.
"""

from dataclasses import dataclass, field


@dataclass
class PublishReleaseConfig:
    """Configuration parameters for publish_release capability."""
    default_provider: str = "github"
    tag_prefix: str = "v"
    max_execution_time: int = 60

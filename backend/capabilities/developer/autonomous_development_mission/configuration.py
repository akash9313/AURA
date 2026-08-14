"""
autonomous_development_mission Capability Configuration.
Defines execution limits, timeouts, patch bounds, and approval policies.
"""

from dataclasses import dataclass, field


@dataclass
class MissionConfig:
    """Configuration parameters for autonomous_development_mission capability."""
    max_total_repair_attempts: int = 3
    max_total_execution_time: int = 600
    max_files_modified: int = 10
    max_total_patch_size_bytes: int = 51200
    max_dependency_changes: int = 5
    max_failed_steps: int = 3
    approval_policy: str = "automatic"  # "automatic", "confirm_before_modify", "preview_only"

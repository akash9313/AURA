"""
project_registry Configuration.
Provides registry persistence settings, prohibited path filters, and verification freshness rules.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class ProjectRegistryConfig:
    """Configuration options for ProjectRegistry Capability."""
    storage_file_name: str = "registry.json"
    prohibited_system_paths: List[str] = field(
        default_factory=lambda: [
            "C:\\Windows",
            "C:\\Program Files",
            "C:\\Program Files (x86)",
            "/System",
            "/usr",
            "/bin",
            "/etc",
            "/var",
            "/dev",
            "/proc",
            "/sys",
        ]
    )
    allow_system_paths: bool = False
    freshness_threshold_seconds: float = 86400.0  # 24 hours
    sensitive_keywords: List[str] = field(
        default_factory=lambda: [
            "password",
            "secret",
            "token",
            "key",
            "bearer",
            "cookie",
            "credential",
            "private_key",
            "access_token",
            "api_key",
        ]
    )

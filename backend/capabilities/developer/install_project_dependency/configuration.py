"""
install_project_dependency Capability Configuration.
Configures package name security validation patterns, installation timeouts, and supported package managers.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class InstallDependencyConfig:
    """Configuration parameters for install_project_dependency capability."""
    install_timeout_sec: float = 60.0
    allowed_package_pattern: str = r"^[a-zA-Z0-9_@/\.-]+$"
    allowed_version_pattern: str = r"^[a-zA-Z0-9_@/\.\-\^~=\<\>\*]+$"

    supported_package_managers: List[str] = field(default_factory=lambda: [
        "npm", "yarn", "pnpm", "bun",
        "pip", "poetry", "uv", "pipenv",
        "flutter", "dart",
        "maven", "gradle",
    ])

"""
Command Builder for install_project_dependency capability.
Constructs safe array of command arguments for npm, yarn, pnpm, bun, pip, poetry, uv, and flutter.
Validates package names against security regex pattern.
"""

import logging
import re
from typing import List, Optional

from capabilities.developer.install_project_dependency.configuration import InstallDependencyConfig

logger = logging.getLogger("AURA.Capabilities.InstallDependency.CommandBuilder")


class UnsafePackageNameError(Exception):
    """Raised when package name or version contains unsafe command injection characters."""
    pass


class CommandBuilder:
    """
    Builds structured command lists for package manager execution.
    """

    def __init__(self, config: Optional[InstallDependencyConfig] = None):
        self.config = config or InstallDependencyConfig()

    def build_command(
        self,
        package_manager: str,
        package_name: str,
        package_version: Optional[str] = None,
        dependency_type: str = "runtime",
        is_dev: bool = False,
    ) -> List[str]:
        """
        Build command argument list.

        Args:
            package_manager: e.g. "npm", "yarn", "pnpm", "bun", "pip", "poetry", "uv", "flutter".
            package_name: Package identifier.
            package_version: Optional version string.
            dependency_type: "runtime", "dev", "optional".
            is_dev: Boolean flag for dev dependency.

        Returns:
            List of command arguments.
        """
        self._validate_security(package_name, package_version)

        pkg_spec = f"{package_name}@{package_version}" if package_version and package_version != "latest" else package_name
        is_dev_dep = is_dev or dependency_type == "dev"
        pkg_mgr = package_manager.lower().strip()

        # 1. Node.js Ecosystem
        if pkg_mgr == "npm":
            cmd = ["npm", "install"]
            if is_dev_dep:
                cmd.append("-D")
            cmd.append(pkg_spec)
            return cmd

        elif pkg_mgr == "yarn":
            cmd = ["yarn", "add"]
            if is_dev_dep:
                cmd.append("--dev")
            cmd.append(pkg_spec)
            return cmd

        elif pkg_mgr == "pnpm":
            cmd = ["pnpm", "add"]
            if is_dev_dep:
                cmd.append("-D")
            cmd.append(pkg_spec)
            return cmd

        elif pkg_mgr == "bun":
            cmd = ["bun", "add"]
            if is_dev_dep:
                cmd.append("-d")
            cmd.append(pkg_spec)
            return cmd

        # 2. Python Ecosystem
        elif pkg_mgr in ("pip", "pipenv"):
            pip_spec = f"{package_name}=={package_version}" if package_version and package_version != "latest" else package_name
            return ["python", "-m", "pip", "install", pip_spec]

        elif pkg_mgr == "poetry":
            cmd = ["poetry", "add"]
            if is_dev_dep:
                cmd.extend(["--group", "dev"])
            cmd.append(pkg_spec)
            return cmd

        elif pkg_mgr == "uv":
            cmd = ["uv", "add"]
            if is_dev_dep:
                cmd.append("--dev")
            cmd.append(pkg_spec)
            return cmd

        # 3. Flutter / Dart
        elif pkg_mgr in ("flutter", "dart"):
            cmd = ["flutter", "pub", "add"]
            if is_dev_dep:
                cmd.append("--dev")
            cmd.append(pkg_spec)
            return cmd

        # Fallback npm
        return ["npm", "install", pkg_spec]

    def _validate_security(self, package_name: str, package_version: Optional[str] = None) -> None:
        """Validate package name and version against regex allowlist."""
        if not package_name or not re.match(self.config.allowed_package_pattern, package_name):
            raise UnsafePackageNameError(f"Security Violation: Package name '{package_name}' contains illegal characters!")

        if package_version and not re.match(self.config.allowed_version_pattern, package_version):
            raise UnsafePackageNameError(f"Security Violation: Package version '{package_version}' contains illegal characters!")

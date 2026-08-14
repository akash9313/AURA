"""
Command Resolver for run_project capability.
Analyzes project configuration files (package.json, pyproject.toml, pubspec.yaml, pom.xml, Makefile)
and resolves exact execution commands without guessing.
Validates commands against security allowlist.
"""

import json
import logging
import os
from typing import Optional, Tuple

from capabilities.developer.open_existing_project.project_detector import ProjectDetector
from capabilities.developer.run_project.configuration import RunProjectConfig

logger = logging.getLogger("AURA.Capabilities.RunProject.CommandResolver")


class UnsafeCommandError(Exception):
    """Raised when resolved command violates security allowlist policy."""
    pass


class CommandResolutionError(Exception):
    """Raised when no valid run command can be resolved from project configuration."""
    pass


class CommandResolver:
    """
    Resolves project run commands based on project metadata and script configurations.
    """

    def __init__(self, config: Optional[RunProjectConfig] = None):
        self.config = config or RunProjectConfig()
        self.detector = ProjectDetector()

    def resolve_command(
        self,
        project_path: str,
        preferred_pkg_mgr: Optional[str] = None,
        preferred_mode: Optional[str] = None,
        preferred_port: Optional[int] = None,
    ) -> Tuple[str, str, Optional[str], Optional[int]]:
        """
        Resolve exact execution command, project_type, package_manager, and port.

        Args:
            project_path: Absolute directory path.
            preferred_pkg_mgr: Optional package manager override.
            preferred_mode: Optional script mode ("dev", "start", "serve").
            preferred_port: Optional port override.

        Returns:
            Tuple of (command_string, project_type, package_manager, default_port).
        """
        meta = self.detector.detect_project(project_path)
        pkg_mgr = preferred_pkg_mgr or meta.package_manager or "npm"
        root_path = meta.root_path

        cmd = ""
        port = preferred_port or self.config.framework_default_ports.get(meta.project_type)

        # 1. Node.js / Next.js / React / Vite / Vue / Angular
        if os.path.isfile(os.path.join(root_path, "package.json")):
            pkg_json_path = os.path.join(root_path, "package.json")
            try:
                with open(pkg_json_path, "r", encoding="utf-8", errors="ignore") as f:
                    pkg_data = json.load(f)

                scripts = pkg_data.get("scripts", {})
                script_key = None

                if preferred_mode and preferred_mode in scripts:
                    script_key = preferred_mode
                else:
                    for candidate in ["dev", "start", "serve", "preview"]:
                        if candidate in scripts:
                            script_key = candidate
                            break

                if script_key:
                    if pkg_mgr == "npm":
                        cmd = f"npm run {script_key}"
                    elif pkg_mgr == "yarn":
                        cmd = f"yarn {script_key}"
                    elif pkg_mgr == "pnpm":
                        cmd = f"pnpm {script_key}"
                    elif pkg_mgr == "bun":
                        cmd = f"bun run {script_key}"
                    else:
                        cmd = f"npm run {script_key}"
                else:
                    cmd = f"node index.js" if os.path.isfile(os.path.join(root_path, "index.js")) else f"npm start"

            except Exception as e:
                logger.warning(f"Error reading package.json for command resolution: {e}")
                cmd = "npm start"

        # 2. Python
        elif meta.project_type == "python":
            pkg_mgr = pkg_mgr or "pip"
            if os.path.isfile(os.path.join(root_path, "manage.py")):
                cmd = f"python manage.py runserver"
                port = port or 8000
            elif os.path.isfile(os.path.join(root_path, "app.py")):
                cmd = f"python app.py"
            elif os.path.isfile(os.path.join(root_path, "main.py")):
                cmd = f"python main.py"
            else:
                cmd = f"python -m pytest"

        # 3. Flutter / Dart
        elif meta.project_type in ("flutter", "dart"):
            pkg_mgr = "pub"
            cmd = "flutter run" if meta.project_type == "flutter" else "dart run"

        # 4. Java / Maven / Gradle
        elif meta.project_type == "java":
            if os.path.isfile(os.path.join(root_path, "pom.xml")):
                pkg_mgr = "maven"
                cmd = "mvn spring-boot:run" if os.name != "nt" else "mvn.cmd spring-boot:run"
            else:
                pkg_mgr = "gradle"
                cmd = "gradle run"

        # 5. C / C++
        elif meta.project_type == "cpp":
            pkg_mgr = "make"
            cmd = "make run" if os.path.isfile(os.path.join(root_path, "Makefile")) else "make"

        # Fallback Generic
        if not cmd:
            cmd = "python main.py" if os.path.isfile(os.path.join(root_path, "main.py")) else "npm start"

        # Security Allowlist Verification
        self._validate_security_policy(cmd)

        logger.info(f"Resolved run command for '{meta.project_name}': '{cmd}' (type: {meta.project_type}, port: {port})")
        return cmd, meta.project_type, pkg_mgr, port

    def _validate_security_policy(self, cmd: str) -> None:
        """Verify command against security allowlist."""
        prefix = cmd.split()[0].lower()
        # Remove trailing .cmd / .exe for Windows binaries
        prefix_clean = prefix.replace(".cmd", "").replace(".exe", "")

        is_allowed = any(prefix_clean.startswith(al) for al in self.config.allowlisted_command_prefixes)
        if not is_allowed:
            raise UnsafeCommandError(f"Command '{cmd}' violates security policy! Prefix '{prefix_clean}' not in allowlist.")

import json
import logging
import os
from typing import Optional, Tuple

from capabilities.developer.open_existing_project.project_detector import ProjectDetector
from capabilities.developer.run_project.configuration import RunProjectConfig

logger = logging.getLogger("AURA.Capabilities.RunProject.CommandResolver")


class UnsafeCommandError(Exception):
    pass


class CommandResolutionError(Exception):
    pass


class CommandResolver:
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
        meta = self.detector.detect_project(project_path)
        pkg_mgr = preferred_pkg_mgr or meta.package_manager or "npm"
        root_path = meta.root_path

        cmd = ""
        port = preferred_port or self.config.framework_default_ports.get(meta.project_type)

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

            except Exception:
                cmd = "npm start"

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

        elif meta.project_type in ("flutter", "dart"):
            pkg_mgr = "pub"
            cmd = "flutter run" if meta.project_type == "flutter" else "dart run"

        elif meta.project_type == "java":
            if os.path.isfile(os.path.join(root_path, "pom.xml")):
                pkg_mgr = "maven"
                cmd = "mvn spring-boot:run" if os.name != "nt" else "mvn.cmd spring-boot:run"
            else:
                pkg_mgr = "gradle"
                cmd = "gradle run"

        elif meta.project_type == "cpp":
            pkg_mgr = "make"
            cmd = "make run" if os.path.isfile(os.path.join(root_path, "Makefile")) else "make"

        if not cmd:
            cmd = "python main.py" if os.path.isfile(os.path.join(root_path, "main.py")) else "npm start"

        self._validate_security_policy(cmd)
        return cmd, meta.project_type, pkg_mgr, port

    def _validate_security_policy(self, cmd: str) -> None:
        prefix = cmd.split()[0].lower()
        prefix_clean = prefix.replace(".cmd", "").replace(".exe", "")

        is_allowed = any(prefix_clean.startswith(al) for al in self.config.allowlisted_command_prefixes)
        if not is_allowed:
            raise UnsafeCommandError(f"Command '{cmd}' violates security policy! Prefix '{prefix_clean}' not in allowlist.")

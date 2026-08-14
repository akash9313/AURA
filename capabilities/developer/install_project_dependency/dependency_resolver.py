import json
import logging
import os
from typing import Dict, Optional, Tuple

logger = logging.getLogger("AURA.Capabilities.InstallDependency.DependencyResolver")


class DependencyConflictError(Exception):
    pass


class DependencyResolver:
    def check_existing_dependency(
        self,
        root_path: str,
        package_name: str,
        requested_version: Optional[str] = None,
    ) -> Tuple[bool, Optional[str]]:
        root_path = os.path.abspath(root_path)

        pkg_json = os.path.join(root_path, "package.json")
        if os.path.isfile(pkg_json):
            try:
                with open(pkg_json, "r", encoding="utf-8", errors="ignore") as f:
                    data = json.load(f)
                deps = data.get("dependencies", {})
                dev_deps = data.get("devDependencies", {})
                all_deps = {**deps, **dev_deps}

                if package_name in all_deps:
                    curr_ver = all_deps[package_name]
                    return True, curr_ver
            except Exception:
                pass

        req_txt = os.path.join(root_path, "requirements.txt")
        if os.path.isfile(req_txt):
            try:
                with open(req_txt, "r", encoding="utf-8", errors="ignore") as f:
                    lines = f.readlines()
                for line in lines:
                    line_clean = line.strip().lower()
                    if line_clean.startswith(package_name.lower()):
                        curr_ver = line_clean.split("==")[-1] if "==" in line_clean else "installed"
                        return True, curr_ver
            except Exception:
                pass

        return False, None

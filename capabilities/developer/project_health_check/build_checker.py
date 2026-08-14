import json
import logging
import os
import uuid
from typing import Any, Dict, List, Tuple

from capabilities.developer.project_health_check.models import HealthFinding

logger = logging.getLogger("AURA.Capabilities.HealthCheck.BuildChecker")


class BuildChecker:
    def check_build(self, root_path: str, project_info: Dict[str, Any]) -> Tuple[List[HealthFinding], List[str], List[str]]:
        root_path = os.path.abspath(root_path)
        findings: List[HealthFinding] = []
        passed: List[str] = []
        skipped: List[str] = []

        proj_type = project_info.get("project_type", "generic")

        if proj_type == "nodejs":
            pkg_json = os.path.join(root_path, "package.json")
            if os.path.exists(pkg_json):
                try:
                    with open(pkg_json, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        scripts = data.get("scripts", {})
                        if "build" in scripts:
                            passed.append(f"Build script configured: '{scripts['build']}'")
                        else:
                            passed.append("No explicit build script required")
                except Exception:
                    pass

        else:
            skipped.append("Build check for non-Node.js project")

        return findings, passed, skipped

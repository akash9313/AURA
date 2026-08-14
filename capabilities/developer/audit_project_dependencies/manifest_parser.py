import json
import logging
import os
import re
from typing import Any, Dict, List, Tuple

logger = logging.getLogger("AURA.Capabilities.AuditDep.ManifestParser")


class ManifestParser:
    def parse_manifests(self, root_path: str, project_info: Dict[str, Any]) -> Dict[str, Dict[str, str]]:
        root_path = os.path.abspath(root_path)
        dependencies: Dict[str, Dict[str, str]] = {}

        pkg_json = os.path.join(root_path, "package.json")
        if os.path.exists(pkg_json):
            try:
                with open(pkg_json, "r", encoding="utf-8") as f:
                    data = json.load(f)

                deps = data.get("dependencies", {})
                for pkg, ver in deps.items():
                    dependencies[pkg] = {"version": str(ver), "type": "runtime", "source": "package.json"}

                dev_deps = data.get("devDependencies", {})
                for pkg, ver in dev_deps.items():
                    if pkg not in dependencies:
                        dependencies[pkg] = {"version": str(ver), "type": "dev", "source": "package.json"}

                peer_deps = data.get("peerDependencies", {})
                for pkg, ver in peer_deps.items():
                    if pkg not in dependencies:
                        dependencies[pkg] = {"version": str(ver), "type": "peer", "source": "package.json"}
            except Exception:
                pass

        req_txt = os.path.join(root_path, "requirements.txt")
        if os.path.exists(req_txt):
            try:
                with open(req_txt, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#"):
                            parts = re.split(r"[==|>=|<=|~=|>|<]", line, 1)
                            pkg = parts[0].strip()
                            ver = parts[1].strip() if len(parts) > 1 else "*"
                            if pkg and pkg not in dependencies:
                                dependencies[pkg] = {"version": ver, "type": "runtime", "source": "requirements.txt"}
            except Exception:
                pass

        return dependencies

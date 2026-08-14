"""
Usage Analyzer for audit_project_dependencies capability.
Scans source files for import/require statements to detect missing and unused dependencies.
"""

import logging
import os
import re
import uuid
from typing import Any, Dict, List, Set, Tuple

from capabilities.developer.audit_project_dependencies.configuration import AuditDependencyConfig
from capabilities.developer.audit_project_dependencies.models import DependencyFinding

logger = logging.getLogger("AURA.Capabilities.AuditDep.UsageAnalyzer")


class UsageAnalyzer:
    """
    Scans project source code to detect missing and unused dependencies.
    """

    def __init__(self, config: AuditDependencyConfig = None):
        self.config = config or AuditDependencyConfig()

    def analyze_usage(
        self,
        root_path: str,
        declared_deps: Dict[str, Dict[str, str]],
    ) -> Tuple[List[DependencyFinding], List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Analyze code imports.

        Returns:
            Tuple of (findings_list, missing_deps_dict_list, unused_deps_dict_list).
        """
        root_path = os.path.abspath(root_path)
        findings: List[DependencyFinding] = []
        missing_list: List[Dict[str, Any]] = []
        unused_list: List[Dict[str, Any]] = []

        imported_packages: Set[str] = set()

        # Regular expressions for JS/TS and Python imports
        js_import_re = re.compile(r"""(?:import\s+.*?\s+from\s+['"]|require\s*\(\s*['"])(@?[a-zA-Z0-9_/-]+)['"]""")
        py_import_re = re.compile(r"""(?:import\s+|from\s+)([a-zA-Z0-9_]+)""")

        for root, dirs, files in os.walk(root_path):
            dirs[:] = [d for d in dirs if d not in self.config.ignore_dirs]

            for f in files:
                ext = os.path.splitext(f)[1].lower()
                if ext in (".js", ".ts", ".jsx", ".tsx", ".py", ".dart", ".java"):
                    full_p = os.path.join(root, f)
                    try:
                        with open(full_p, "r", encoding="utf-8", errors="ignore") as file_obj:
                            content = file_obj.read()
                            if ext in (".js", ".ts", ".jsx", ".tsx"):
                                for match in js_import_re.findall(content):
                                    # Normalize scoped or nested import (e.g. "lodash/get" -> "lodash")
                                    pkg = match.split("/")[0] if not match.startswith("@") else "/".join(match.split("/")[:2])
                                    imported_packages.add(pkg)
                            elif ext == ".py":
                                for match in py_import_re.findall(content):
                                    imported_packages.add(match)
                    except Exception:
                        pass

        # 1. Detect Missing Dependencies (Imported in source but absent in manifest)
        builtin_js = {"fs", "path", "http", "https", "os", "crypto", "events", "util", "stream", "buffer", "child_process", "url"}
        builtin_py = {"os", "sys", "json", "time", "re", "math", "random", "logging", "asyncio", "typing", "unittest", "dataclasses", "uuid", "shutil", "tempfile", "hashlib", "subprocess", "enum"}

        for pkg in imported_packages:
            if pkg.startswith(".") or pkg in builtin_js or pkg in builtin_py:
                continue

            if pkg not in declared_deps:
                finding = DependencyFinding(
                    finding_id=f"MIS-{uuid.uuid4().hex[:8]}",
                    severity="HIGH",
                    category="missing",
                    package=pkg,
                    description=f"Package '{pkg}' is imported in source code but not declared in dependency manifest.",
                    evidence=f"Imported package '{pkg}' missing from manifest",
                    impact="Application will fail at runtime with missing module error when executed in clean environment.",
                    recommendation=f"Add '{pkg}' to declared dependencies in manifest.",
                    confidence=0.90,
                )
                findings.append(finding)
                missing_list.append(finding.to_dict())

        # 2. Detect Unused Dependencies (Declared in manifest but not imported in source)
        # Exempt common tooling/dev packages that aren't directly imported in source
        exempt_patterns = {"typescript", "jest", "vitest", "mocha", "eslint", "prettier", "nodemon", "webpack", "vite", "babel", "tailwind", "postcss", "rimraf", "cross-env", "dotenv"}

        for pkg, info in declared_deps.items():
            if info.get("type") == "dev" or pkg in exempt_patterns or any(ex in pkg for ex in ("plugin", "config", "types", "cli")):
                continue

            if pkg not in imported_packages:
                finding = DependencyFinding(
                    finding_id=f"UNU-{uuid.uuid4().hex[:8]}",
                    severity="LOW",
                    category="unused",
                    package=pkg,
                    description=f"Declared dependency '{pkg}' appears to be unused in source code.",
                    evidence=f"Package '{pkg}' not imported in source files",
                    impact="Increases install payload and maintenance surface without providing runtime utility.",
                    recommendation=f"Review if '{pkg}' is needed or remove it from manifest.",
                    confidence=0.80,
                )
                findings.append(finding)
                unused_list.append(finding.to_dict())

        return findings, missing_list, unused_list

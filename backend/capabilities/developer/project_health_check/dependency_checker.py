"""
Dependency Checker for project_health_check capability.
Inspects dependency manifests, lockfile presence, and missing dependency declarations.
"""

import json
import logging
import os
import uuid
from typing import Any, Dict, List, Tuple

from capabilities.developer.project_health_check.models import HealthFinding

logger = logging.getLogger("AURA.Capabilities.HealthCheck.DependencyChecker")


class DependencyChecker:
    """
    Checks dependency health without modifying files or installing packages.
    """

    def check_dependencies(self, root_path: str, project_info: Dict[str, Any]) -> Tuple[List[HealthFinding], List[str], List[str]]:
        """
        Check dependency health.

        Returns:
            Tuple of (findings_list, passed_checks_list, skipped_checks_list).
        """
        root_path = os.path.abspath(root_path)
        findings: List[HealthFinding] = []
        passed: List[str] = []
        skipped: List[str] = []

        proj_type = project_info.get("project_type", "generic")

        if proj_type == "nodejs":
            pkg_json = os.path.join(root_path, "package.json")
            if os.path.exists(pkg_json):
                passed.append("package.json manifest exists")
                try:
                    with open(pkg_json, "r", encoding="utf-8") as f:
                        json.load(f)
                    passed.append("package.json is valid JSON")
                except Exception as e:
                    findings.append(HealthFinding(
                        finding_id=f"DEP-{uuid.uuid4().hex[:8]}",
                        severity="CRITICAL",
                        category="dependency",
                        title="Malformed package.json",
                        description=f"Syntax error in package.json manifest: {e}",
                        evidence="package.json parse failure",
                        recommendation="Fix package.json formatting.",
                        confidence=1.0,
                    ))

                # Check lockfile presence
                has_lock = any(os.path.exists(os.path.join(root_path, l)) for l in ("package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb"))
                if has_lock:
                    passed.append("Lockfile present")
                else:
                    findings.append(HealthFinding(
                        finding_id=f"DEP-{uuid.uuid4().hex[:8]}",
                        severity="MEDIUM",
                        category="dependency",
                        title="Missing Lockfile",
                        description="No package-lock.json or yarn.lock file found.",
                        evidence="No lockfile in project root",
                        recommendation="Run 'npm install' or 'yarn' to generate a lockfile for reproducible builds.",
                        confidence=0.90,
                    ))

                # Check node_modules presence
                if os.path.exists(os.path.join(root_path, "node_modules")):
                    passed.append("node_modules directory present")
                else:
                    findings.append(HealthFinding(
                        finding_id=f"DEP-{uuid.uuid4().hex[:8]}",
                        severity="HIGH",
                        category="dependency",
                        title="Missing node_modules Directory",
                        description="Project dependencies are not installed.",
                        evidence="node_modules folder missing",
                        recommendation="Run 'npm install' or install_project_dependency.",
                        confidence=0.95,
                    ))

        elif proj_type == "python":
            has_reqs = os.path.exists(os.path.join(root_path, "requirements.txt")) or os.path.exists(os.path.join(root_path, "pyproject.toml"))
            if has_reqs:
                passed.append("Python dependency manifest exists")
            else:
                findings.append(HealthFinding(
                    finding_id=f"DEP-{uuid.uuid4().hex[:8]}",
                    severity="MEDIUM",
                    category="dependency",
                    title="Missing Python Dependency Manifest",
                    description="No requirements.txt or pyproject.toml found.",
                    evidence="No dependency manifest in root",
                    recommendation="Create requirements.txt specifying required packages.",
                    confidence=0.85,
                ))

        else:
            skipped.append("Dependency check for generic project type")

        logger.info(f"Dependency Check completed. Found {len(findings)} issues.")
        return findings, passed, skipped

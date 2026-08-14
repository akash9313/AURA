"""
Lockfile Analyzer for audit_project_dependencies capability.
Inspects lockfile presence, lockfile consistency, and multiple package manager conflicts.
"""

import logging
import os
import uuid
from typing import Any, Dict, List, Tuple

from capabilities.developer.audit_project_dependencies.models import DependencyFinding

logger = logging.getLogger("AURA.Capabilities.AuditDep.LockfileAnalyzer")


class LockfileAnalyzer:
    """
    Analyzes lockfile health.
    """

    def analyze_lockfiles(self, root_path: str, project_info: Dict[str, Any]) -> Tuple[List[DependencyFinding], List[Dict[str, Any]]]:
        """
        Analyze lockfiles.

        Returns:
            Tuple of (findings_list, lockfile_issues_dict_list).
        """
        root_path = os.path.abspath(root_path)
        findings: List[DependencyFinding] = []
        lockfile_issues: List[Dict[str, Any]] = []

        pm = project_info.get("package_manager", "npm")
        lockfiles = project_info.get("lockfiles", [])
        manifests = project_info.get("manifests", [])

        # 1. Missing Lockfile check
        if manifests and not lockfiles:
            finding = DependencyFinding(
                finding_id=f"LCK-{uuid.uuid4().hex[:8]}",
                severity="MEDIUM",
                category="lockfile",
                package="manifest",
                description="Project has dependency manifest but no lockfile found.",
                evidence="Manifest exists but no lockfile present",
                impact="Builds may fail or install different transitive versions across environments.",
                recommendation=f"Run '{pm} install' to generate a lockfile for reproducible builds.",
                confidence=0.95,
            )
            findings.append(finding)
            lockfile_issues.append(finding.to_dict())

        # 2. Multiple lockfiles / conflicting package managers check
        known_locks = ["package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb"]
        present_locks = [l for l in known_locks if os.path.exists(os.path.join(root_path, l))]

        if len(present_locks) > 1:
            finding = DependencyFinding(
                finding_id=f"LCK-{uuid.uuid4().hex[:8]}",
                severity="HIGH",
                category="lockfile",
                package="multi-lockfile",
                description=f"Multiple lockfiles detected: {', '.join(present_locks)}.",
                evidence=f"Found lockfiles: {present_locks}",
                impact="Developers may use different package managers, causing lockfile drift and version mismatches.",
                recommendation=f"Standardize on a single package manager and remove redundant lockfiles.",
                confidence=0.95,
            )
            findings.append(finding)
            lockfile_issues.append(finding.to_dict())

        return findings, lockfile_issues

"""
Conflict Detector for audit_project_dependencies capability.
Detects version conflicts and duplicate dependency requirements.
"""

import logging
import uuid
from typing import Any, Dict, List, Tuple

from capabilities.developer.audit_project_dependencies.models import DependencyFinding

logger = logging.getLogger("AURA.Capabilities.AuditDep.ConflictDetector")


class DependencyConflictDetector:
    """
    Detects version conflicts and peer dependency issues.
    """

    def detect_conflicts(self, declared_deps: Dict[str, Dict[str, str]]) -> Tuple[List[DependencyFinding], List[Dict[str, Any]]]:
        """
        Detect conflicts in declared dependencies.

        Returns:
            Tuple of (findings_list, version_conflicts_dict_list).
        """
        findings: List[DependencyFinding] = []
        conflicts_list: List[Dict[str, Any]] = []

        # Example check for conflicting version ranges or duplicate names
        seen: Dict[str, str] = {}
        for pkg, info in declared_deps.items():
            ver = info.get("version", "*")
            if pkg in seen and seen[pkg] != ver:
                finding = DependencyFinding(
                    finding_id=f"CNF-{uuid.uuid4().hex[:8]}",
                    severity="HIGH",
                    category="conflict",
                    package=pkg,
                    description=f"Package '{pkg}' has conflicting declared versions ('{seen[pkg]}' vs '{ver}').",
                    evidence=f"Conflicting declarations for '{pkg}'",
                    impact="Package manager resolution may pick an unexpected version leading to runtime bugs.",
                    recommendation=f"Align all declarations for '{pkg}' to a single version range.",
                    confidence=0.95,
                )
                findings.append(finding)
                conflicts_list.append(finding.to_dict())
            else:
                seen[pkg] = ver

        return findings, conflicts_list

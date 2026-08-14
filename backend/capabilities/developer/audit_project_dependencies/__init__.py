"""
AURA `audit_project_dependencies` Capability Subsystem (`backend/capabilities/developer/audit_project_dependencies/`).
Analyzes project dependency configurations across Node.js, Python, Flutter, Java, and C/C++, detecting missing, unused,
conflicting, and vulnerable dependencies in a strictly READ-ONLY manner.
"""

from capabilities.developer.audit_project_dependencies.capability import AuditProjectDependenciesCapability
from capabilities.developer.audit_project_dependencies.configuration import AuditDependencyConfig
from capabilities.developer.audit_project_dependencies.conflict_detector import DependencyConflictDetector
from capabilities.developer.audit_project_dependencies.events import AuditDependencyEvent
from capabilities.developer.audit_project_dependencies.lockfile_analyzer import LockfileAnalyzer
from capabilities.developer.audit_project_dependencies.manifest_parser import ManifestParser
from capabilities.developer.audit_project_dependencies.models import AuditInputParams, DependencyAuditResult, DependencyFinding
from capabilities.developer.audit_project_dependencies.project_analyzer import AuditProjectAnalyzer
from capabilities.developer.audit_project_dependencies.report_generator import AuditReportGenerator
from capabilities.developer.audit_project_dependencies.service import AuditProjectDependenciesService
from capabilities.developer.audit_project_dependencies.usage_analyzer import UsageAnalyzer
from capabilities.developer.audit_project_dependencies.vulnerability_checker import VulnerabilityChecker

__all__ = [
    "AuditProjectDependenciesCapability",
    "AuditProjectDependenciesService",
    "AuditProjectAnalyzer",
    "ManifestParser",
    "LockfileAnalyzer",
    "UsageAnalyzer",
    "DependencyConflictDetector",
    "VulnerabilityChecker",
    "AuditReportGenerator",
    "AuditDependencyConfig",
    "AuditInputParams",
    "DependencyFinding",
    "DependencyAuditResult",
    "AuditDependencyEvent",
]

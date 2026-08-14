"""
audit_project_dependencies Capability Events.
Published to EventBus during manifest analysis, lockfile inspection, usage scanning, conflict detection, security audit, and report generation lifecycle.
"""

from enum import Enum


class AuditDependencyEvent(Enum):
    """Event definitions for audit_project_dependencies capability."""
    CAPABILITY_STARTED = "capability_started"
    DEPENDENCY_ANALYSIS_STARTED = "dependency_analysis_started"
    PACKAGE_MANAGER_DETECTED = "package_manager_detected"
    MANIFEST_ANALYZED = "manifest_analyzed"
    LOCKFILE_ANALYZED = "lockfile_analyzed"
    DEPENDENCY_GRAPH_RESOLVED = "dependency_graph_resolved"
    CONFLICT_DETECTED = "conflict_detected"
    SECURITY_AUDIT_STARTED = "security_audit_started"
    SECURITY_AUDIT_COMPLETED = "security_audit_completed"
    DEPENDENCY_REPORT_GENERATED = "dependency_report_generated"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

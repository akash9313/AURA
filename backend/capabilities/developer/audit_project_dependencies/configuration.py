"""
audit_project_dependencies Capability Configuration.
Defines audit scan thresholds and directory exclusion settings.
"""

from dataclasses import dataclass, field


@dataclass
class AuditDependencyConfig:
    """Configuration parameters for audit_project_dependencies capability."""
    max_scan_depth: int = 5
    ignore_dirs: set = field(default_factory=lambda: {
        ".git", ".aura_snapshots", "node_modules", ".venv", "venv", "__pycache__", "build", "dist", ".next"
    })

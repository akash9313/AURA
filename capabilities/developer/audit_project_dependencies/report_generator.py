import logging
from typing import Any, Dict, List, Tuple

from capabilities.developer.audit_project_dependencies.models import DependencyFinding

logger = logging.getLogger("AURA.Capabilities.AuditDep.ReportGenerator")


class AuditReportGenerator:
    def generate_report(self, findings: List[DependencyFinding]) -> Tuple[str, List[str]]:
        severities = [f.severity for f in findings]

        if "CRITICAL" in severities:
            health_status = "UNHEALTHY"
        elif "HIGH" in severities:
            health_status = "DEGRADED"
        elif "MEDIUM" in severities or "LOW" in severities:
            health_status = "HEALTHY_WITH_WARNINGS"
        else:
            health_status = "HEALTHY"

        recommendations: List[str] = []
        for f in sorted(findings, key=lambda x: {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}.get(x.severity, 5)):
            if f.recommendation and f.recommendation not in recommendations:
                recommendations.append(f.recommendation)

        if not recommendations:
            recommendations.append("All project dependencies appear clean and healthy.")

        return health_status, recommendations

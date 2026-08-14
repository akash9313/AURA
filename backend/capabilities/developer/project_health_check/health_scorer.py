"""
Health Scorer for project_health_check capability.
Calculates 0-100 health score, dimension scores, overall health status, and deployment readiness.
"""

import logging
from typing import Any, Dict, List, Optional, Tuple

from capabilities.developer.project_health_check.configuration import HealthCheckConfig
from capabilities.developer.project_health_check.models import HealthFinding

logger = logging.getLogger("AURA.Capabilities.HealthCheck.HealthScorer")


class HealthScorer:
    """
    Calculates weighted project health score and status.
    """

    def __init__(self, config: Optional[HealthCheckConfig] = None):
        self.config = config or HealthCheckConfig()

    def evaluate_health_score(
        self,
        findings: List[HealthFinding],
    ) -> Tuple[int, str, str, Dict[str, int], List[str]]:
        """
        Evaluate score, status, readiness, dimension scores, and recommended actions.

        Returns:
            Tuple of (score, health_status, deployment_readiness, dimension_scores_dict, recommended_actions_list).
        """
        score = 100
        severities = [f.severity for f in findings]

        for s in severities:
            if s == "CRITICAL":
                score -= self.config.weight_critical
            elif s == "HIGH":
                score -= self.config.weight_high
            elif s == "MEDIUM":
                score -= self.config.weight_medium
            elif s == "LOW":
                score -= self.config.weight_low

        score = max(0, min(100, score))

        # Determine Health Status
        if score < 60 or "CRITICAL" in severities:
            health_status = "UNHEALTHY"
        elif score < 80 or "HIGH" in severities:
            health_status = "DEGRADED"
        elif score < 95 or "MEDIUM" in severities:
            health_status = "HEALTHY_WITH_WARNINGS"
        else:
            health_status = "HEALTHY"

        # Determine Deployment Readiness
        if health_status in ("UNHEALTHY", "DEGRADED"):
            deployment_readiness = "NOT_READY"
        elif health_status == "HEALTHY_WITH_WARNINGS":
            deployment_readiness = "READY_WITH_WARNINGS"
        else:
            deployment_readiness = "READY"

        # Dimension Scores
        dimension_scores: Dict[str, int] = {
            "dependency": 100,
            "configuration": 100,
            "environment": 100,
            "git": 100,
            "test": 100,
            "security": 100,
        }

        for f in findings:
            cat = f.category.lower()
            if cat in dimension_scores:
                deduction = self.config.weight_critical if f.severity == "CRITICAL" else (
                    self.config.weight_high if f.severity == "HIGH" else (
                        self.config.weight_medium if f.severity == "MEDIUM" else self.config.weight_low
                    )
                )
                dimension_scores[cat] = max(0, dimension_scores[cat] - deduction)

        # Generate Recommended Actions
        recommended_actions: List[str] = []
        for f in sorted(findings, key=lambda x: {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}.get(x.severity, 5)):
            if f.recommendation and f.recommendation not in recommended_actions:
                recommended_actions.append(f.recommendation)

        logger.info(f"Health Scorer evaluated score={score}, status='{health_status}', readiness='{deployment_readiness}'")
        return score, health_status, deployment_readiness, dimension_scores, recommended_actions

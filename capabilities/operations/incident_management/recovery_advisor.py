"""
incident_management Recovery Advisor.
Generates structured recovery action recommendations with risk assessment and confidence ratings.
Enforces non-destructive policy (automatic_execution is ALWAYS False).
"""

from typing import Any, Dict, List, Optional


class RecoveryAdvisor:
    """Generates structured recovery recommendations without executing them automatically."""

    @staticmethod
    def recommend(
        severity: str,
        correlations: List[Dict[str, Any]],
        root_cause: Dict[str, Any],
        deployment_id: Optional[str] = None,
        symptoms: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Synthesizes recovery recommendations based on incident evidence, severity, and correlation findings.
        """
        recommendations: List[Dict[str, Any]] = []

        has_deployment_corr = any(c.get("type") == "DEPLOYMENT_CORRELATION" for c in correlations)
        has_commit_corr = any(c.get("type") == "COMMIT_CORRELATION" for c in correlations)

        # Recommendation 1: Rollback Deployment (if deployment correlated or SEV-1/SEV-2)
        if deployment_id or has_deployment_corr:
            recommendations.append({
                "action": "Rollback deployment",
                "target_capability": "release_recovery",
                "recommended_inputs": {
                    "deployment_id": deployment_id,
                    "recovery_strategy": "ROLLBACK_DEPLOYMENT",
                },
                "reason": f"Incident correlates with recent deployment '{deployment_id or 'latest'}'. Reverting traffic restores system health quickly.",
                "evidence": [c.get("summary") for c in correlations if "DEPLOYMENT" in c.get("type", "")],
                "risk": "Low. Reverts traffic to previous verified deployment candidate.",
                "confidence": 0.85 if has_deployment_corr else 0.7,
                "automatic_execution": False,  # NON-DESTRUCTIVE: Requires user approval or Planner decision
            })

        # Recommendation 2: Run Automated Code Debug Loop
        if has_commit_corr or severity in ("SEV-2", "SEV-3"):
            recommendations.append({
                "action": "Run debug_project",
                "target_capability": "debug_project",
                "recommended_inputs": {},
                "reason": "Inspect application stack trace and diagnose recent code/runtime errors.",
                "evidence": [c.get("summary") for c in correlations if "COMMIT" in c.get("type", "")],
                "risk": "None (Read-only analysis and diagnostic pipeline).",
                "confidence": 0.8,
                "automatic_execution": False,
            })

        # Recommendation 3: Run Project Tests
        recommendations.append({
            "action": "Run project tests",
            "target_capability": "run_project_tests",
            "recommended_inputs": {},
            "reason": "Execute test suite to verify whether regression exists in local repository.",
            "evidence": ["Verify unit/integration test baseline."],
            "risk": "None.",
            "confidence": 0.9,
            "automatic_execution": False,
        })

        # Recommendation 4: Wait and Continue Monitoring
        if severity == "SEV-4":
            recommendations.append({
                "action": "Wait and continue monitoring",
                "target_capability": "production_monitor",
                "recommended_inputs": {"monitoring_mode": "CONTINUOUS", "duration": 300.0},
                "reason": "Minor transient anomaly detected. Observe metric trends before initiating active recovery.",
                "evidence": ["Transient symptom pattern."],
                "risk": "None.",
                "confidence": 0.75,
                "automatic_execution": False,
            })

        return recommendations

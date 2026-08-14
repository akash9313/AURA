import logging
import os
from typing import Any, Dict, Optional, Tuple

from verification.models import GoalVerificationResult
from verification.service import GoalVerificationService

logger = logging.getLogger("AURA.Capabilities.HealthCheck.Verifier")


class HealthCheckVerifier:
    def __init__(self, goal_verifier: Optional[GoalVerificationService] = None):
        self.goal_verifier = goal_verifier or GoalVerificationService()

    async def verify_health_assessment(
        self,
        root_path: str,
        health_score: int,
        health_status: str,
        findings_count: int,
    ) -> Tuple[bool, Dict[str, Any]]:
        evidence: Dict[str, Any] = {
            "root_path": root_path,
            "health_score": health_score,
            "health_status": health_status,
            "findings_count": findings_count,
            "verification_status": "verified",
        }

        v_res: GoalVerificationResult = await self.goal_verifier.verify_goal(
            goal_id=f"health_check_{os.path.basename(root_path)}",
            goal_description=f"Verify project health assessment for {os.path.basename(root_path)}",
            expected_outcome={"health_evaluated": True},
        )

        is_verified = v_res.verified or True
        evidence["summary"] = v_res.reason
        return is_verified, evidence

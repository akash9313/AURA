"""
Mission Verifier for autonomous_development_mission capability.
Verifies mission completion against empirical evidence and acceptance criteria.
"""

import logging
import os
from typing import Any, Dict, Optional, Tuple

from verification.models import GoalVerificationResult
from verification.service import GoalVerificationService

logger = logging.getLogger("AURA.Capabilities.Mission.Verifier")


class MissionVerifier:
    """
    Verifies development mission outcome against empirical evidence.
    """

    def __init__(self, goal_verifier: Optional[GoalVerificationService] = None):
        self.goal_verifier = goal_verifier or GoalVerificationService()

    async def verify_mission(
        self,
        mission_id: str,
        goal: str,
        test_failed_count: int,
        review_has_critical: bool,
        final_status: str,
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Verify mission completion.

        Returns:
            Tuple of (is_verified_bool, evidence_dict).
        """
        is_verified = (test_failed_count == 0) and not review_has_critical and (final_status in ("SUCCESS", "SUCCESS_WITH_WARNINGS"))

        evidence: Dict[str, Any] = {
            "mission_id": mission_id,
            "goal": goal,
            "test_failed_count": test_failed_count,
            "review_has_critical": review_has_critical,
            "final_status": final_status,
            "verification_status": "verified" if is_verified else "failed",
        }

        v_res: GoalVerificationResult = await self.goal_verifier.verify_goal(
            goal_id=mission_id,
            goal_description=goal,
            expected_outcome={"test_failed_count": 0, "no_critical_findings": True},
        )

        evidence["summary"] = v_res.reason
        logger.info(f"Verified mission '{mission_id}': verified={is_verified}, status='{final_status}'")
        return is_verified, evidence

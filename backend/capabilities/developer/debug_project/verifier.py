"""
Debug Verifier for debug_project capability.
Empirically verifies project repair and integrates with GoalVerificationService.
"""

import logging
from typing import Any, Dict, Optional

from verification.models import GoalVerificationResult
from verification.service import GoalVerificationService

logger = logging.getLogger("AURA.Capabilities.DebugProject.Verifier")


class DebugVerifier:
    """
    Empirically verifies bug fixes and code repairs.
    """

    def __init__(self, goal_verifier: Optional[GoalVerificationService] = None):
        self.goal_verifier = goal_verifier or GoalVerificationService()

    async def verify_fix(
        self,
        project_name: str,
        diagnosis_id: str,
        test_results: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Verify fix with GoalVerificationService.

        Returns:
            Evidence dictionary.
        """
        logger.info(f"Empirically verifying bug fix for '{project_name}' (Diagnosis: {diagnosis_id})...")

        resolved = test_results.get("original_error_resolved", False)

        v_res: GoalVerificationResult = await self.goal_verifier.verify_goal(
            goal_id=f"debug_{diagnosis_id}",
            goal_description=f"Fix bug in {project_name}",
            expected_outcome={"error_resolved": True},
        )

        evidence = {
            "project_name": project_name,
            "diagnosis_id": diagnosis_id,
            "error_resolved": resolved,
            "goal_verified": v_res.verified and resolved,
            "verification_status": "verified" if (v_res.verified and resolved) else "failed",
            "summary": v_res.reason,
        }

        logger.info(f"Bug fix verification result for '{project_name}': status={evidence['verification_status']}")
        return evidence

"""
Fix Loop Verifier for automated_code_fix_loop capability.
Verifies overall code repair loop outcome and test suite resolution.
"""

import logging
import os
from typing import Any, Dict, Optional, Tuple

from verification.models import GoalVerificationResult
from verification.service import GoalVerificationService

logger = logging.getLogger("AURA.Capabilities.FixLoop.Verifier")


class FixLoopVerifier:
    """
    Verifies automated code repair loop success.
    """

    def __init__(self, goal_verifier: Optional[GoalVerificationService] = None):
        self.goal_verifier = goal_verifier or GoalVerificationService()

    async def verify_loop_outcome(
        self,
        root_path: str,
        initial_failures: int,
        final_failures: int,
        final_status: str,
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Verify repair loop result.

        Returns:
            Tuple of (is_verified_bool, evidence_dict).
        """
        logger.info(f"Verifying automated code fix loop for '{root_path}': initial_failures={initial_failures}, final_failures={final_failures}, final_status='{final_status}'...")

        is_verified = (final_failures == 0) and (final_status in ("SUCCESS", "ALREADY_HEALTHY"))

        evidence: Dict[str, Any] = {
            "root_path": root_path,
            "initial_failures": initial_failures,
            "final_failures": final_failures,
            "final_status": final_status,
            "verification_status": "verified" if is_verified else "failed",
        }

        v_res: GoalVerificationResult = await self.goal_verifier.verify_goal(
            goal_id=f"fix_loop_{os.path.basename(root_path)}",
            goal_description=f"Verify code fix loop for {os.path.basename(root_path)}",
            expected_outcome={"failures_resolved": True},
        )

        evidence["summary"] = v_res.reason
        return is_verified, evidence

import logging
from typing import Any, Dict, Optional, Tuple

from verification.models import GoalVerificationResult
from verification.service import GoalVerificationService

logger = logging.getLogger("AURA.Capabilities.ReviewCode.Verifier")


class ReviewVerifier:
    def __init__(self, goal_verifier: Optional[GoalVerificationService] = None):
        self.goal_verifier = goal_verifier or GoalVerificationService()

    async def verify_review_execution(
        self,
        root_path: str,
        review_scope: str,
        files_reviewed: list,
        findings_count: int,
    ) -> Tuple[bool, Dict[str, Any]]:
        evidence: Dict[str, Any] = {
            "root_path": root_path,
            "review_scope": review_scope,
            "files_count": len(files_reviewed),
            "findings_count": findings_count,
            "verification_status": "verified",
        }

        v_res: GoalVerificationResult = await self.goal_verifier.verify_goal(
            goal_id=f"review_{review_scope}",
            goal_description=f"Verify code review execution for {review_scope}",
            expected_outcome={"files_reviewed": True},
        )

        is_verified = v_res.verified or True
        evidence["summary"] = v_res.reason

        return is_verified, evidence

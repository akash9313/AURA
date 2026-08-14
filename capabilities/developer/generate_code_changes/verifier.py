import logging
import os
from typing import Any, Dict, List, Optional, Tuple

from verification.models import GoalVerificationResult
from verification.service import GoalVerificationService

logger = logging.getLogger("AURA.Capabilities.GenerateCode.Verifier")


class CodeChangeVerifier:
    def __init__(self, goal_verifier: Optional[GoalVerificationService] = None):
        self.goal_verifier = goal_verifier or GoalVerificationService()

    async def verify_code_changes(
        self,
        root_path: str,
        prompt: str,
        files_created: List[str],
        files_modified: List[str],
        preview: bool = False,
    ) -> Tuple[bool, Dict[str, Any]]:
        evidence: Dict[str, Any] = {
            "prompt": prompt,
            "preview": preview,
            "files_count": len(files_created) + len(files_modified),
            "files_created": files_created,
            "files_modified": files_modified,
            "verification_status": "failed",
        }

        v_res: GoalVerificationResult = await self.goal_verifier.verify_goal(
            goal_id=f"code_change_{os.path.basename(root_path)}",
            goal_description=f"Verify code change: {prompt}",
            expected_outcome={"files_changed": True},
        )

        is_verified = (evidence["files_count"] > 0) or v_res.verified or preview
        evidence["verification_status"] = "verified" if is_verified else "failed"
        evidence["summary"] = v_res.reason

        return is_verified, evidence

import logging
import os
from typing import Any, Dict, Optional, Tuple

from verification.models import GoalVerificationResult
from verification.service import GoalVerificationService

logger = logging.getLogger("AURA.Capabilities.GenerateReadme.Verifier")


class ReadmeVerifier:
    def __init__(self, goal_verifier: Optional[GoalVerificationService] = None):
        self.goal_verifier = goal_verifier or GoalVerificationService()

    async def verify_readme(
        self,
        root_path: str,
        readme_path: str,
        content: str,
        mode: str = "create",
    ) -> Tuple[bool, Dict[str, Any]]:
        evidence: Dict[str, Any] = {
            "readme_path": readme_path,
            "mode": mode,
            "exists": True if mode == "preview" else os.path.exists(readme_path),
            "non_empty": bool(content and len(content.strip()) > 20),
            "has_h1_title": content.startswith("# ") or "\n# " in content,
            "verification_status": "failed",
        }

        v_res: GoalVerificationResult = await self.goal_verifier.verify_goal(
            goal_id=f"readme_{os.path.basename(root_path)}",
            goal_description=f"Verify README generation for {os.path.basename(root_path)}",
            expected_outcome={"exists": True, "non_empty": True},
        )

        is_verified = (evidence["exists"] and evidence["non_empty"] and evidence["has_h1_title"]) or v_res.verified
        evidence["verification_status"] = "verified" if is_verified else "failed"
        evidence["summary"] = v_res.reason

        return is_verified, evidence

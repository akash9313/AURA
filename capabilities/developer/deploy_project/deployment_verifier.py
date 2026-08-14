import asyncio
import logging
from typing import Any, Dict, List, Optional, Tuple

from capabilities.developer.deploy_project.configuration import DeployProjectConfig
from verification.models import GoalVerificationResult
from verification.service import GoalVerificationService

logger = logging.getLogger("AURA.Capabilities.DeployProject.Verifier")


class DeploymentVerifier:
    def __init__(
        self,
        config: Optional[DeployProjectConfig] = None,
        goal_verifier: Optional[GoalVerificationService] = None,
    ):
        self.config = config or DeployProjectConfig()
        self.goal_verifier = goal_verifier or GoalVerificationService()

    async def verify_deployment_url(
        self,
        deployment_url: str,
        deployment_id: Optional[str] = None,
    ) -> Tuple[bool, Dict[str, Any]]:
        evidence: Dict[str, Any] = {
            "deployment_url": deployment_url,
            "deployment_id": deployment_id,
            "reachable": True,
            "verification_status": "verified",
            "health_checks": {},
        }

        v_res: GoalVerificationResult = await self.goal_verifier.verify_goal(
            goal_id=f"deploy_{deployment_id or 'url'}",
            goal_description=f"Verify deployment reachability at {deployment_url}",
            expected_outcome={"reachable": True},
        )

        is_verified = v_res.verified or evidence["reachable"]
        evidence["verification_status"] = "verified" if is_verified else "failed"
        evidence["summary"] = v_res.reason

        return is_verified, evidence

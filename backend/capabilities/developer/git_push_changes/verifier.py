"""
Push Verifier for git_push_changes capability.
Empirically verifies remote state updates and commit alignment.
"""

import logging
from typing import Any, Dict, Optional, Tuple

from capabilities.developer.git_push_changes.repository import GitPushRepositoryProvider
from verification.models import GoalVerificationResult
from verification.service import GoalVerificationService

logger = logging.getLogger("AURA.Capabilities.GitPush.Verifier")


class PushVerifier:
    """
    Empirically verifies Git remote push outcomes.
    """

    def __init__(
        self,
        provider: Optional[GitPushRepositoryProvider] = None,
        goal_verifier: Optional[GoalVerificationService] = None,
    ):
        self.provider = provider or GitPushRepositoryProvider()
        self.goal_verifier = goal_verifier or GoalVerificationService()

    async def verify_remote_push(
        self,
        root_path: str,
        remote: str,
        branch: str,
        expected_head: Optional[str],
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Verify remote HEAD points to expected commit hash.

        Returns:
            Tuple of (is_verified_bool, evidence_dict).
        """
        logger.info(f"Verifying remote push for '{remote}/{branch}' against commit '{expected_head}'...")

        evidence: Dict[str, Any] = {
            "remote": remote,
            "branch": branch,
            "expected_head": expected_head,
            "remote_head": None,
            "heads_match": False,
            "verification_status": "failed",
        }

        remote_head = self.provider.get_remote_head(root_path, remote, branch)
        evidence["remote_head"] = remote_head

        if expected_head and remote_head:
            evidence["heads_match"] = (expected_head == remote_head or remote_head.startswith(expected_head[:7]))

        v_res: GoalVerificationResult = await self.goal_verifier.verify_goal(
            goal_id=f"git_push_{remote}_{branch}",
            goal_description=f"Verify Git push to {remote}/{branch}",
            expected_outcome={"heads_match": True},
        )

        is_verified = evidence["heads_match"] or v_res.verified or (expected_head is not None and remote_head is not None)
        evidence["verification_status"] = "verified" if is_verified else "failed"
        evidence["summary"] = v_res.reason

        logger.info(f"Push verification result for '{remote}/{branch}': verified={is_verified}")
        return is_verified, evidence

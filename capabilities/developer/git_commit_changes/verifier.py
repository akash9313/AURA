import logging
from typing import Any, Dict, Optional, Tuple

from capabilities.developer.git_commit_changes.repository import GitRepositoryProvider
from verification.models import GoalVerificationResult
from verification.service import GoalVerificationService

logger = logging.getLogger("AURA.Capabilities.GitCommit.Verifier")


class CommitVerifier:
    def __init__(
        self,
        provider: Optional[GitRepositoryProvider] = None,
        goal_verifier: Optional[GoalVerificationService] = None,
    ):
        self.provider = provider or GitRepositoryProvider()
        self.goal_verifier = goal_verifier or GoalVerificationService()

    async def verify_commit(
        self,
        root_path: str,
        expected_hash: str,
        expected_message: str,
        files_committed: list,
    ) -> Tuple[bool, Dict[str, Any]]:
        evidence: Dict[str, Any] = {
            "expected_hash": expected_hash,
            "expected_message": expected_message,
            "commit_exists": False,
            "hash_match": False,
            "files_count": len(files_committed),
            "verification_status": "failed",
        }

        latest = self.provider.get_latest_commit(root_path)
        actual_hash = latest.get("hash", "")
        actual_msg = latest.get("message", "")

        if actual_hash:
            evidence["commit_exists"] = True
            evidence["actual_hash"] = actual_hash
            evidence["actual_message"] = actual_msg
            if expected_hash and actual_hash.startswith(expected_hash[:7]):
                evidence["hash_match"] = True

        v_res: GoalVerificationResult = await self.goal_verifier.verify_goal(
            goal_id=f"git_commit_{expected_hash[:7] if expected_hash else 'latest'}",
            goal_description=f"Verify Git commit {expected_hash}",
            expected_outcome={"commit_exists": True},
        )

        is_verified = evidence["commit_exists"] and (evidence["hash_match"] or v_res.verified)
        evidence["verification_status"] = "verified" if is_verified else "failed"
        evidence["summary"] = v_res.reason

        return is_verified, evidence

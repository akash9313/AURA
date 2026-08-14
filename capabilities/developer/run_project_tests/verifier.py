import logging
from typing import Any, Dict, Optional, Tuple

from verification.models import GoalVerificationResult
from verification.service import GoalVerificationService

logger = logging.getLogger("AURA.Capabilities.RunTests.Verifier")


class TestVerifier:
    def __init__(self, goal_verifier: Optional[GoalVerificationService] = None):
        self.goal_verifier = goal_verifier or GoalVerificationService()

    async def verify_test_run(
        self,
        root_path: str,
        test_scope: str,
        exit_code: int,
        tests_passed: int,
        tests_failed: int,
    ) -> Tuple[bool, str, Dict[str, Any]]:
        if exit_code != 0 or tests_failed > 0:
            v_status = "failed"
            is_verified = False
        elif test_scope == "all":
            v_status = "verified"
            is_verified = True
        else:
            v_status = "passed_scope"
            is_verified = True

        evidence: Dict[str, Any] = {
            "root_path": root_path,
            "test_scope": test_scope,
            "exit_code": exit_code,
            "tests_passed": tests_passed,
            "tests_failed": tests_failed,
            "verification_status": v_status,
        }

        v_res: GoalVerificationResult = await self.goal_verifier.verify_goal(
            goal_id=f"test_run_{test_scope}",
            goal_description=f"Verify test execution for {test_scope}",
            expected_outcome={"no_failed_tests": True},
        )

        evidence["summary"] = v_res.reason
        return is_verified, v_status, evidence

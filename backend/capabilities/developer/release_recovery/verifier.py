"""
Release Recovery Verifier for release_recovery capability.
Verifies post-recovery application health and test pass rates.
"""

import logging
from typing import Any, Dict, Optional, Tuple

from capabilities.developer.project_health_check.service import ProjectHealthCheckService
from capabilities.developer.run_project_tests.service import RunProjectTestsService

logger = logging.getLogger("AURA.Capabilities.ReleaseRecovery.Verifier")


class ReleaseRecoveryVerifier:
    """
    Verifies post-recovery state.
    """

    def __init__(
        self,
        health_service: Optional[ProjectHealthCheckService] = None,
        test_service: Optional[RunProjectTestsService] = None,
    ):
        self.health_service = health_service or ProjectHealthCheckService()
        self.test_service = test_service or RunProjectTestsService()

    async def verify_recovery(self, repo_path: str) -> Tuple[bool, Dict[str, Any], Dict[str, Any], str]:
        """
        Verify post-recovery health and tests.

        Returns:
            Tuple of (is_verified_bool, health_after_dict, test_after_dict, message_str).
        """
        health_res = await self.health_service.execute_health_check({"project_path": repo_path})
        health_dict = health_res.to_dict()

        test_res = await self.test_service.execute_run_tests({"project_path": repo_path})
        test_dict = test_res.to_dict()

        h_status = health_dict.get("overall_status", "healthy")
        t_failed = test_dict.get("tests_failed", 0)

        if h_status in ("critical", "unhealthy") or t_failed > 0:
            return False, health_dict, test_dict, f"Recovery verification failed: health={h_status}, tests_failed={t_failed}."

        return True, health_dict, test_dict, f"Successfully verified post-recovery health ({h_status}) and passing tests."

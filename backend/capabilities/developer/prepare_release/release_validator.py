"""
Release Validator for prepare_release capability.
Evaluates release blockers, warnings, and release readiness.
"""

import logging
from typing import Any, Dict, List, Tuple

logger = logging.getLogger("AURA.Capabilities.Release.ReleaseValidator")


class ReleaseValidator:
    """
    Validates release candidate readiness.
    """

    def validate_release(
        self,
        test_res: Dict[str, Any],
        review_res: Dict[str, Any],
        health_res: Dict[str, Any],
        commit_count: int,
        is_clean_worktree: bool,
    ) -> Tuple[List[str], List[str], str]:
        """
        Validate release candidate criteria.

        Returns:
            Tuple of (blockers_list, warnings_list, release_readiness_str).
        """
        blockers: List[str] = []
        warnings: List[str] = []

        # 1. Test failures check
        tests_failed = test_res.get("tests_failed", 0)
        if tests_failed > 0:
            blockers.append(f"Release blocked: {tests_failed} test(s) failed in unit/integration test suite.")

        # 2. Critical Code Review / Security findings check
        overall_risk = review_res.get("overall_risk", "LOW")
        findings = review_res.get("findings", [])
        critical_cnt = sum(1 for f in findings if f.get("severity") in ("CRITICAL", "HIGH"))

        if overall_risk == "CRITICAL" or critical_cnt > 0:
            blockers.append(f"Release blocked: {critical_cnt} CRITICAL security findings or CRITICAL risk in code review.")

        # 3. Worktree Cleanliness Warning
        if not is_clean_worktree:
            warnings.append("Working tree contains uncommitted modifications.")

        # 4. Commit count check
        if commit_count == 0:
            return blockers, warnings, "NO_RELEASE_REQUIRED"

        # 5. Determine Readiness
        if blockers:
            readiness = "BLOCKED"
        elif warnings:
            readiness = "READY_WITH_WARNINGS"
        else:
            readiness = "READY"

        logger.info(f"Validated release candidate: blockers={len(blockers)}, warnings={len(warnings)}, readiness='{readiness}'")
        return blockers, warnings, readiness

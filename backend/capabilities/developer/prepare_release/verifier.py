"""
Release Verifier for prepare_release capability.
Verifies release candidate assembly and readiness state.
"""

import logging
from typing import Any, Dict, Tuple

logger = logging.getLogger("AURA.Capabilities.Release.Verifier")


class ReleaseVerifier:
    """
    Verifies release candidate payload consistency.
    """

    def verify_candidate(self, candidate_dict: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Verify release candidate.

        Returns:
            Tuple of (is_verified_bool, status_reason).
        """
        readiness = candidate_dict.get("release_readiness")
        blockers = candidate_dict.get("blockers", [])

        if readiness == "READY" and len(blockers) > 0:
            return False, "Verification failed: release marked READY while unresolved blockers exist."

        if readiness == "BLOCKED" and len(blockers) == 0:
            return False, "Verification failed: release marked BLOCKED without recorded blockers."

        return True, f"Release candidate verified cleanly with readiness '{readiness}'."

import logging
from typing import Any, Dict, Tuple

logger = logging.getLogger("AURA.Capabilities.Release.Verifier")


class ReleaseVerifier:
    def verify_candidate(self, candidate_dict: Dict[str, Any]) -> Tuple[bool, str]:
        readiness = candidate_dict.get("release_readiness")
        blockers = candidate_dict.get("blockers", [])

        if readiness == "READY" and len(blockers) > 0:
            return False, "Verification failed: release marked READY while unresolved blockers exist."

        if readiness == "BLOCKED" and len(blockers) == 0:
            return False, "Verification failed: release marked BLOCKED without recorded blockers."

        return True, f"Release candidate verified cleanly with readiness '{readiness}'."

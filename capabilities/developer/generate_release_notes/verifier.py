import logging
import re
from typing import Any, Dict, Tuple

logger = logging.getLogger("AURA.Capabilities.ReleaseNotes.Verifier")


class ReleaseNotesVerifier:
    def verify_release_notes(self, result_dict: Dict[str, Any], notes_text: str) -> Tuple[bool, str]:
        if not notes_text or not notes_text.strip():
            return False, "Release notes text is empty."

        secret_patterns = [
            r"(?i)(api[_-]?key|secret[_-]?key|auth[_-]?token)\s*[:=]\s*['\"]([^'\"]+)['\"]",
            r"-----BEGIN\s+(?:RSA\s+)?PRIVATE\s+KEY-----",
        ]

        for pat in secret_patterns:
            if re.search(pat, notes_text):
                return False, "Security verification failed: generated release notes contain potential unredacted secrets."

        commit_count = result_dict.get("commit_count", 0)
        return True, f"Release notes verified cleanly across {commit_count} commit(s) with zero unredacted secrets."

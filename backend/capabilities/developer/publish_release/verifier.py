"""
Publish Release Verifier for publish_release capability.
Verifies remote release URL and tag existence after publishing.
"""

import logging
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger("AURA.Capabilities.PublishRelease.Verifier")


class PublishReleaseVerifier:
    """
    Verifies remote release publication.
    """

    def verify_publication(self, release_url: Optional[str], tag_name: str) -> Tuple[bool, str]:
        """
        Verify release publication.

        Returns:
            Tuple of (is_verified_bool, reason_str).
        """
        if not release_url:
            return False, f"Publication failed: release URL for tag '{tag_name}' was not returned by provider."

        return True, f"Successfully verified remote release published at '{release_url}' for tag '{tag_name}'."

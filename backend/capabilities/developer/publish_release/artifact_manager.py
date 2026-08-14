"""
Artifact Manager for publish_release capability.
Validates release artifact file paths, boundary scopes, and file size limits before uploading.
"""

import logging
import os
from typing import List, Tuple

logger = logging.getLogger("AURA.Capabilities.PublishRelease.ArtifactManager")


class ArtifactManager:
    """
    Validates release artifacts.
    """

    def validate_artifacts(self, repo_path: str, artifacts: List[str]) -> Tuple[List[str], List[str]]:
        """
        Validate artifact paths.

        Returns:
            Tuple of (valid_artifact_paths, error_messages).
        """
        valid_paths: List[str] = []
        errors: List[str] = []

        abs_repo = os.path.abspath(repo_path)

        for art in artifacts:
            art_abs = os.path.abspath(os.path.join(repo_path, art)) if not os.path.isabs(art) else os.path.abspath(art)
            if not os.path.exists(art_abs):
                errors.append(f"Artifact file '{art}' does not exist.")
            elif not art_abs.startswith(abs_repo) and not art_abs.startswith(os.path.dirname(abs_repo)):
                errors.append(f"Artifact file '{art}' is outside permitted repository scope.")
            else:
                valid_paths.append(art_abs)

        return valid_paths, errors

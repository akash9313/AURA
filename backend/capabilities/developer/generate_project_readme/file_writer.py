"""
File Writer for generate_project_readme capability.
Enforces security boundaries, secret scanning, and file modification policies.
"""

import logging
import os
import re
from typing import Optional, Tuple

from capabilities.developer.generate_project_readme.configuration import GenerateReadmeConfig

logger = logging.getLogger("AURA.Capabilities.GenerateReadme.FileWriter")


class PathTraversalError(Exception):
    """Raised when output file attempts path traversal outside project root."""
    pass


class SecretInDocumentationError(Exception):
    """Raised when secret patterns are detected in generated documentation content."""
    pass


class FileWriter:
    """
    Handles file writing with strict security boundaries and secret scanning.
    """

    def __init__(self, config: Optional[GenerateReadmeConfig] = None):
        self.config = config or GenerateReadmeConfig()

    def write_readme(
        self,
        root_path: str,
        content: str,
        output_filename: str = "README.md",
        mode: str = "create",
        overwrite: bool = False,
    ) -> Tuple[bool, str, str]:
        """
        Write or preview README content.

        Returns:
            Tuple of (success_bool, target_file_path, log_message).
        """
        root_path = os.path.abspath(root_path)

        # 1. Validate Path Traversal
        target_path = os.path.abspath(os.path.join(root_path, output_filename))
        if not target_path.startswith(root_path):
            raise PathTraversalError(f"Security boundary violation: target path '{output_filename}' is outside project root!")

        # 2. Secret Scan
        if self.config.secret_scan_enabled:
            self._scan_for_secrets(content)

        # 3. Preview Mode Guard
        if mode == "preview":
            logger.info(f"Preview mode active. Skipping file write to '{target_path}'.")
            return True, target_path, "Preview ready. File not modified."

        # 4. Overwrite Guard for Create Mode
        if mode == "create" and os.path.exists(target_path) and not overwrite:
            logger.warning(f"File '{target_path}' already exists and overwrite is False.")
            return False, target_path, f"File '{output_filename}' already exists. Use mode='update', mode='regenerate', or overwrite=True."

        # 5. Write File
        try:
            with open(target_path, "w", encoding="utf-8") as f:
                f.write(content)
            logger.info(f"Successfully wrote README file to '{target_path}'")
            return True, target_path, f"Successfully wrote {output_filename}"
        except Exception as e:
            logger.error(f"Failed to write README file '{target_path}': {e}")
            return False, target_path, str(e)

    def _scan_for_secrets(self, content: str) -> None:
        """Scan generated markdown for hardcoded tokens, secret keys, or private key blocks."""
        secret_patterns = [
            r"ghp_[a-zA-Z0-9]{36}",
            r"sk_live_[a-zA-Z0-9]{24}",
            r"-----BEGIN (RSA|OPENSSH|EC|PRIVATE) KEY-----",
            r"(?i)password\s*=\s*['\"][^'\"]{8,}['\"]",
        ]
        for pat in secret_patterns:
            if re.search(pat, content):
                raise SecretInDocumentationError(f"Secret pattern matched in generated README content! (Pattern: {pat})")

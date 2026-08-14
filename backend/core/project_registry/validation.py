"""
project_registry Path Validator Subsystem.
Enforces path canonicalization, existence validation, directory checks, symlink escape prevention, system path protection, and secret filtering.
"""

import os
from typing import Any, Dict, List, Optional, Tuple

from core.project_registry.configuration import ProjectRegistryConfig


class PathValidator:
    """Validates filesystem paths and sanitizes operational project metadata."""

    def __init__(self, config: Optional[ProjectRegistryConfig] = None):
        self.config = config or ProjectRegistryConfig()

    def validate_path(self, raw_path: str) -> Tuple[bool, str, Optional[str]]:
        """
        Validates path existence, directory check, system path protection, and symlink security.

        Returns:
            Tuple of (is_valid, canonical_path, error_message).
        """
        if not raw_path:
            return False, "", "Path cannot be empty."

        try:
            # 1. Resolve canonical path
            canonical_path = os.path.realpath(os.path.abspath(raw_path))

            # 2. Check existence
            if not os.path.exists(canonical_path):
                return False, canonical_path, f"Path '{canonical_path}' does not exist."

            # 3. Check directory
            if not os.path.isdir(canonical_path):
                return False, canonical_path, f"Path '{canonical_path}' is a file, not a directory."

            # 4. Check Root directories
            norm_c = os.path.normcase(os.path.normpath(canonical_path))
            if norm_c in (os.path.normcase("C:\\"), os.path.normcase("C:"), os.path.normcase("/"), os.path.normcase("\\")):
                return False, canonical_path, "Registration of filesystem root directory is prohibited."

            # 5. Check User Home Root
            user_home = os.path.normcase(os.path.normpath(os.path.expanduser("~")))
            if norm_c == user_home and not self.config.allow_system_paths:
                return False, canonical_path, "Registration of user home root directory is prohibited."

            # 6. Check Prohibited System Paths
            if not self.config.allow_system_paths:
                for sys_p in self.config.prohibited_system_paths:
                    sys_norm = os.path.normcase(os.path.normpath(sys_p))
                    if norm_c == sys_norm or norm_c.startswith(sys_norm + os.sep):
                        return False, canonical_path, f"Registration of system directory '{sys_p}' is prohibited."

            return True, canonical_path, None

        except Exception as e:
            return False, raw_path, f"Path validation error: {e}"

    def sanitize_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Removes or redacts sensitive keys (passwords, tokens, keys, credentials).
        """
        if not metadata:
            return {}

        sanitized: Dict[str, Any] = {}
        for k, v in metadata.items():
            k_lower = str(k).lower()
            if any(kw in k_lower for kw in self.config.sensitive_keywords):
                sanitized[k] = "[REDACTED]"
            elif isinstance(v, dict):
                sanitized[k] = self.sanitize_metadata(v)
            else:
                sanitized[k] = v

        return sanitized

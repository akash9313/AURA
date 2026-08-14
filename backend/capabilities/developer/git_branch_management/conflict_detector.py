"""
Conflict Detector for git_branch_management capability.
Validates branch naming syntax and evaluates worktree dirty state & deletion safety boundaries.
"""

import logging
import re
from typing import List, Set, Tuple

from capabilities.developer.git_branch_management.configuration import GitBranchConfig

logger = logging.getLogger("AURA.Capabilities.GitBranch.ConflictDetector")


class BranchConflictDetector:
    """
    Validates branch names and safety policy rules.
    """

    def __init__(self, config: GitBranchConfig = None):
        self.config = config or GitBranchConfig()

    def validate_branch_name(self, name: str) -> Tuple[bool, str]:
        """
        Validate branch name against Git ref format rules.

        Returns:
            Tuple of (is_valid_bool, error_reason).
        """
        if not name or not name.strip():
            return False, "Branch name cannot be empty."

        name = name.strip()

        if name.startswith("-") or name.startswith("/") or name.endswith("/") or name.endswith("."):
            return False, f"Branch name '{name}' has invalid leading or trailing characters."

        # Invalid characters or patterns according to git-check-ref-format
        invalid_patterns = [
            r"\.\.",  # double dot
            r"~", r"\^", r":", r"\?", r"\*", r"\[", r"\\",  # control or wildcard chars
            r"@\{",  # reflog ref
            r"\s",  # whitespace
        ]

        for pat in invalid_patterns:
            if re.search(pat, name):
                return False, f"Branch name '{name}' contains invalid pattern or character matching '{pat}'."

        if "//" in name or "/." in name:
            return False, f"Branch name '{name}' contains consecutive separators or dot components."

        return True, "Branch name is valid."

    def is_protected_branch(self, name: str) -> bool:
        """Check if branch name is protected."""
        name_lower = name.lower()
        if name_lower in self.config.protected_branches:
            return True
        for p in self.config.protected_branches:
            if p.endswith("/*") and name_lower.startswith(p[:-2]):
                return True
        return False

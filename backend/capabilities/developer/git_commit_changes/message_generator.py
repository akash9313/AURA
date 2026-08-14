"""
Commit Message Generator for git_commit_changes capability.
Generates concise semantic commit messages based on diff analysis and modified file basenames.
"""

import logging
import os
from typing import List, Optional

from capabilities.developer.git_commit_changes.status import GitStatusReport

logger = logging.getLogger("AURA.Capabilities.GitCommit.MessageGenerator")


class CommitMessageGenerator:
    """
    Generates structured commit messages from git diff context.
    """

    def generate_message(
        self,
        user_message: Optional[str],
        status_report: GitStatusReport,
    ) -> str:
        """
        Return validated user message or auto-generated commit message.
        """
        if user_message and user_message.strip():
            return user_message.strip()

        target_files = status_report.staged_files or status_report.modified_files or status_report.untracked_files
        if not target_files:
            return "Update project files"

        first_file = os.path.basename(target_files[0])
        count = len(target_files)

        if count == 1:
            return f"Update {first_file}"
        else:
            return f"Update {first_file} and {count - 1} other files"

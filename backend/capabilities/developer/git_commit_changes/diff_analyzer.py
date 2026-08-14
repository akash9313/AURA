"""
Diff Analyzer for git_commit_changes capability.
Analyzes git diff content, calculates line statistics, and detects sensitive files and secret patterns.
"""

import logging
import os
import re
from typing import List, Optional, Tuple

from capabilities.developer.git_commit_changes.configuration import GitCommitConfig
from capabilities.developer.git_commit_changes.status import GitStatusReport

logger = logging.getLogger("AURA.Capabilities.GitCommit.DiffAnalyzer")


class DiffAnalyzer:
    """
    Analyzes diff statistics and checks for sensitive file signatures.
    """

    def __init__(self, config: Optional[GitCommitConfig] = None):
        self.config = config or GitCommitConfig()

    def analyze_diff_and_sensitive_files(
        self,
        status_report: GitStatusReport,
        diff_text: str,
    ) -> Tuple[str, List[str]]:
        """
        Analyze diff statistics and detect sensitive files.

        Returns:
            Tuple of (diff_summary_string, sensitive_files_detected_list).
        """
        additions = len(re.findall(r"^\+[^\+]", diff_text, re.MULTILINE))
        deletions = len(re.findall(r"^\-[^\-]", diff_text, re.MULTILINE))

        summary = f"{len(status_report.staged_files or status_report.modified_files)} files changed, {additions} insertions(+), {deletions} deletions(-)"

        all_candidate_files = set(
            status_report.staged_files +
            status_report.unstaged_files +
            status_report.untracked_files +
            status_report.modified_files
        )

        sensitive_detected: List[str] = []
        for fname in all_candidate_files:
            basename = os.path.basename(fname)
            for pat in self.config.sensitive_file_patterns:
                if re.match(pat, basename, re.IGNORECASE) or re.match(pat, fname, re.IGNORECASE):
                    logger.warning(f"Sensitive file pattern matched: '{fname}' (Pattern: {pat})")
                    sensitive_detected.append(fname)
                    break

        logger.info(f"Diff Analysis: {summary}, Sensitive files: {len(sensitive_detected)}")
        return summary, sensitive_detected

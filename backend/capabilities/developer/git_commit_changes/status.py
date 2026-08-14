"""
Git Status Analyzer for git_commit_changes capability.
Parses git status --porcelain into structured file categories and status reports.
"""

import logging
from dataclasses import dataclass, field
from typing import List

logger = logging.getLogger("AURA.Capabilities.GitCommit.Status")


@dataclass
class GitStatusReport:
    """Structured report representing Git working tree state."""
    branch: str = "main"
    modified_files: List[str] = field(default_factory=list)
    added_files: List[str] = field(default_factory=list)
    deleted_files: List[str] = field(default_factory=list)
    renamed_files: List[str] = field(default_factory=list)
    untracked_files: List[str] = field(default_factory=list)
    staged_files: List[str] = field(default_factory=list)
    unstaged_files: List[str] = field(default_factory=list)

    @property
    def has_changes(self) -> bool:
        return bool(self.staged_files or self.unstaged_files or self.untracked_files or self.modified_files)


class GitStatusAnalyzer:
    """
    Parses porcelain status output into GitStatusReport.
    """

    def analyze_status(self, porcelain_output: str, branch: str = "main") -> GitStatusReport:
        """Parse porcelain output lines."""
        report = GitStatusReport(branch=branch)

        for line in porcelain_output.splitlines():
            if len(line) < 4:
                continue
            index_code = line[0]
            worktree_code = line[1]
            fname = line[3:].strip()

            # Handle rename syntax "old -> new"
            if "->" in fname:
                fname = fname.split("->")[-1].strip()

            # Staged vs Unstaged
            if index_code not in (" ", "?"):
                report.staged_files.append(fname)
            if worktree_code != " ":
                report.unstaged_files.append(fname)

            # File Categories
            if index_code == "?" and worktree_code == "?":
                report.untracked_files.append(fname)
            elif index_code == "M" or worktree_code == "M":
                report.modified_files.append(fname)
            elif index_code == "A" or worktree_code == "A":
                report.added_files.append(fname)
            elif index_code == "D" or worktree_code == "D":
                report.deleted_files.append(fname)
            elif index_code == "R" or worktree_code == "R":
                report.renamed_files.append(fname)

        return report

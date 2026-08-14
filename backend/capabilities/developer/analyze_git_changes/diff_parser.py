"""
Diff Parser for analyze_git_changes capability.
Parses unified diff strings and status porcelain output to extract file lists and line addition/deletion counts.
"""

import logging
import re
from typing import Any, Dict, List, Set, Tuple

logger = logging.getLogger("AURA.Capabilities.GitAnalysis.DiffParser")


class DiffParser:
    """
    Parses unified diffs and status porcelain records.
    """

    def parse_status_and_diff(self, status_records: List[Tuple[str, str]], diff_text: str) -> Dict[str, Any]:
        """
        Parse status records and diff text.

        Returns:
            Dictionary containing files_changed, files_added, files_modified, files_deleted, files_renamed, lines_added, lines_deleted.
        """
        files_added: Set[str] = set()
        files_modified: Set[str] = set()
        files_deleted: Set[str] = set()
        files_renamed: Set[str] = set()

        for st, fn in status_records:
            st_clean = st.strip()
            if "A" in st or st == "??":
                files_added.add(fn)
            elif "D" in st:
                files_deleted.add(fn)
            elif "R" in st:
                files_renamed.add(fn)
            elif "M" in st:
                files_modified.add(fn)

        lines_added = 0
        lines_deleted = 0

        current_file = None
        for line in diff_text.splitlines():
            if line.startswith("--- a/"):
                old_f = line[6:]
            elif line.startswith("+++ b/"):
                new_f = line[6:]
                if new_f != "/dev/null":
                    current_file = new_f
                    if new_f not in files_added and new_f not in files_deleted and new_f not in files_renamed:
                        files_modified.add(new_f)
            elif line.startswith("+") and not line.startswith("+++"):
                lines_added += 1
            elif line.startswith("-") and not line.startswith("---"):
                lines_deleted += 1

        all_changed = sorted(list(files_added | files_modified | files_deleted | files_renamed))

        return {
            "files_changed": all_changed,
            "files_added": sorted(list(files_added)),
            "files_modified": sorted(list(files_modified)),
            "files_deleted": sorted(list(files_deleted)),
            "files_renamed": sorted(list(files_renamed)),
            "lines_added": lines_added,
            "lines_deleted": lines_deleted,
        }

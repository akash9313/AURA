import logging
from typing import Any, Dict, List

from capabilities.developer.analyze_git_changes.models import GitAnalysisResult

logger = logging.getLogger("AURA.Capabilities.GitAnalysis.SummaryGenerator")


class SummaryGenerator:
    def generate_summary(self, res: GitAnalysisResult) -> str:
        if not res.files_changed:
            return f"No Git changes detected in scope '{res.analysis_scope}' for branch '{res.branch}'."

        lines = [
            f"Git Change Summary ({res.analysis_scope} on branch '{res.branch}'):",
            f"- Total files changed: {len(res.files_changed)} (+{res.lines_added} / -{res.lines_deleted} lines)",
        ]

        if res.files_added:
            lines.append(f"  * Added ({len(res.files_added)}): {res.files_added}")
        if res.files_modified:
            lines.append(f"  * Modified ({len(res.files_modified)}): {res.files_modified}")
        if res.files_deleted:
            lines.append(f"  * Deleted ({len(res.files_deleted)}): {res.files_deleted}")

        if res.file_categories:
            cat_strs = [f"{k}: {len(v)}" for k, v in res.file_categories.items()]
            lines.append(f"- Categories: {', '.join(cat_strs)}")

        if res.dependency_changes:
            lines.append(f"- Dependency changes detected in {len(res.dependency_changes)} file(s).")
        if res.database_changes:
            lines.append(f"- Database migration changes detected in {len(res.database_changes)} file(s).")
        if res.security_findings:
            lines.append(f"- SECURITY ATTENTION REQUIRED: {len(res.security_findings)} sensitive finding(s) detected!")

        lines.append(f"- Evaluated Risk Level: {res.risk_level}")

        return "\n".join(lines)

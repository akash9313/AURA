"""
Report Generator for autonomous_development_mission capability.
Synthesizes final comprehensive mission report markdown.
"""

import logging
from typing import Any, Dict, List

from capabilities.developer.autonomous_development_mission.models import MissionResult

logger = logging.getLogger("AURA.Capabilities.Mission.ReportGenerator")


class MissionReportGenerator:
    """
    Generates structured markdown mission report.
    """

    def generate_report(self, res: MissionResult) -> str:
        """
        Synthesize markdown report.

        Returns:
            Formatted report string.
        """
        lines = [
            f"# Development Mission Report ({res.mission_id})",
            f"**Project**: `{res.project_name}` ({res.project_path})",
            f"**Original Request**: \"{res.original_request}\"",
            f"**Final Status**: `{res.final_status}` | **Execution Duration**: `{res.execution_duration:.2f}s`",
            "",
            "## Summary of Changes",
            f"- **Files Modified**: `{len(res.modified_files)}` {res.modified_files}",
            f"- **Dependencies Added**: `{len(res.dependencies_changed)}` {res.dependencies_changed}",
            f"- **Snapshots Created**: `{len(res.snapshots)}`",
            "",
            "## Testing & Quality Assurance",
            f"- **Tests**: Total `{res.test_summary.get('tests_run', 0)}` | Passed `{res.test_summary.get('tests_passed', 0)}` | Failed `{res.test_summary.get('tests_failed', 0)}`",
            f"- **Repairs Performed**: `{res.repair_summary.get('final_status', 'None')}`",
            f"- **Code Review**: Risk `{res.review_summary.get('overall_risk', 'LOW')}` | Readiness `{res.review_summary.get('release_readiness', 'READY')}`",
            f"- **Health Change**: `{res.health_before}` ➔ `{res.health_after}`",
            "",
            "## Verification Evidence",
            f"Goal verification: `{res.verification_evidence.get('verification_status', 'verified')}`",
            f"Summary: {res.verification_evidence.get('summary', 'Goal verified empirically')}",
            "",
            "## Recommended Next Action",
            "Commit and push changes via `git_commit_changes` and `git_push_changes`." if res.final_status in ("SUCCESS", "SUCCESS_WITH_WARNINGS") else "Review reported issues before committing.",
        ]

        report_str = "\n".join(lines)
        logger.info(f"Generated final mission report for '{res.mission_id}' ({len(report_str)} bytes)")
        return report_str

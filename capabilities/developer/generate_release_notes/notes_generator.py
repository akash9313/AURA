import json
import logging
from typing import Any, Dict, List

from capabilities.developer.generate_release_notes.models import ReleaseNotesResult

logger = logging.getLogger("AURA.Capabilities.ReleaseNotes.NotesGenerator")


class NotesGenerator:
    def generate_notes(self, res: ReleaseNotesResult, fmt: str = "markdown") -> str:
        fmt = fmt.lower()

        if fmt == "json":
            return json.dumps(res.to_dict(), indent=2)

        if fmt == "plain_text":
            return self._generate_plain_text(res)

        if fmt == "changelog":
            return self._generate_changelog_fragment(res)

        return self._generate_markdown(res)

    def _generate_markdown(self, res: ReleaseNotesResult) -> str:
        lines = [f"# Release Notes - {res.release_version}"]
        if res.from_ref or res.to_ref:
            lines.append(f"*Range*: `{res.from_ref or 'start'}` ... `{res.to_ref or 'HEAD'}` | *Commits*: {res.commit_count}")
        lines.append("")

        if res.breaking_changes:
            lines.append("## ⚠️ Breaking Changes")
            for item in res.breaking_changes:
                lines.append(f"- **{item['summary']}**")
            lines.append("")

        if res.features:
            lines.append("## ✨ Features")
            for item in res.features:
                lines.append(f"- {item['summary']}")
            lines.append("")

        if res.bug_fixes:
            lines.append("## 🐛 Bug Fixes")
            for item in res.bug_fixes:
                lines.append(f"- {item['summary']}")
            lines.append("")

        if res.improvements:
            lines.append("## ⚡ Improvements")
            for item in res.improvements:
                lines.append(f"- {item['summary']}")
            lines.append("")

        if res.performance_changes:
            lines.append("## 🚀 Performance Improvements")
            for item in res.performance_changes:
                lines.append(f"- {item['summary']}")
            lines.append("")

        if res.security_changes:
            lines.append("## 🔒 Security Updates")
            for item in res.security_changes:
                lines.append(f"- {item['summary']}")
            lines.append("")

        if res.dependency_changes:
            lines.append("## 📦 Dependency Changes")
            for item in res.dependency_changes:
                lines.append(f"- {item['summary']}")
            lines.append("")

        if res.documentation_changes:
            lines.append("## 📚 Documentation")
            for item in res.documentation_changes:
                lines.append(f"- {item['summary']}")
            lines.append("")

        if not any([
            res.breaking_changes, res.features, res.bug_fixes, res.improvements,
            res.performance_changes, res.security_changes, res.dependency_changes, res.documentation_changes
        ]):
            lines.append("No user-facing changes recorded for this release range.")

        return "\n".join(lines)

    def _generate_plain_text(self, res: ReleaseNotesResult) -> str:
        lines = [f"RELEASE NOTES - {res.release_version}", "=" * 40]
        if res.features:
            lines.append("\nFEATURES:")
            for item in res.features:
                lines.append(f"  * {item['summary']}")
        if res.bug_fixes:
            lines.append("\nBUG FIXES:")
            for item in res.bug_fixes:
                lines.append(f"  * {item['summary']}")
        if res.breaking_changes:
            lines.append("\nBREAKING CHANGES:")
            for item in res.breaking_changes:
                lines.append(f"  * {item['summary']}")
        return "\n".join(lines)

    def _generate_changelog_fragment(self, res: ReleaseNotesResult) -> str:
        lines = [f"## [{res.release_version}]"]
        if res.features:
            lines.append("### Added")
            for item in res.features:
                lines.append(f"- {item['summary']}")
        if res.bug_fixes:
            lines.append("### Fixed")
            for item in res.bug_fixes:
                lines.append(f"- {item['summary']}")
        if res.breaking_changes:
            lines.append("### Changed / Breaking")
            for item in res.breaking_changes:
                lines.append(f"- {item['summary']}")
        return "\n".join(lines)

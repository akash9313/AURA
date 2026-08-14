"""
Change Classifier for generate_release_notes capability.
Classifies commit messages and diff evidence into features, bug fixes, breaking changes, security updates, and performance improvements with confidence metrics.
"""

import logging
import os
import re
from typing import Any, Dict, List, Tuple

logger = logging.getLogger("AURA.Capabilities.ReleaseNotes.ChangeClassifier")


class ChangeClassifier:
    """
    Classifies commits and diffs into release note sections.
    """

    def classify_changes(self, commits: List[Dict[str, str]], files_changed: List[str]) -> Dict[str, List[Dict[str, Any]]]:
        """
        Classify commits and files.

        Returns:
            Dictionary mapping section_name -> List of items with summary, evidence, confidence, source_commits, source_files.
        """
        categories: Dict[str, List[Dict[str, Any]]] = {
            "features": [],
            "bug_fixes": [],
            "improvements": [],
            "performance_changes": [],
            "security_changes": [],
            "breaking_changes": [],
            "dependency_changes": [],
            "documentation_changes": [],
        }

        # 1. Classify Commits by Message & Conventional Commit Prefixes
        for c in commits:
            msg = c["message"].strip()
            msg_lower = msg.lower()
            chash = c["hash"][:7]

            item = {
                "summary": msg,
                "evidence": f"Commit {chash}: '{msg}'",
                "confidence": 0.90,
                "source_commits": [chash],
                "source_files": files_changed[:5],
            }

            # Breaking Change
            if "breaking" in msg_lower or "BREAKING CHANGE" in msg:
                item["confidence"] = 0.95
                categories["breaking_changes"].append(item)
            # Feature
            elif msg_lower.startswith("feat") or "add " in msg_lower or "implement " in msg_lower:
                categories["features"].append(item)
            # Bug Fix
            elif msg_lower.startswith("fix") or "fix " in msg_lower or "bug" in msg_lower or "patch" in msg_lower:
                categories["bug_fixes"].append(item)
            # Security
            elif "sec" in msg_lower or "auth" in msg_lower or "vuln" in msg_lower or "token" in msg_lower:
                categories["security_changes"].append(item)
            # Performance
            elif msg_lower.startswith("perf") or "performance" in msg_lower or "optimize" in msg_lower:
                categories["performance_changes"].append(item)
            # Documentation
            elif msg_lower.startswith("docs") or "readme" in msg_lower or "doc" in msg_lower:
                categories["documentation_changes"].append(item)
            # Dependency
            elif "dep" in msg_lower or "bump" in msg_lower or "upgrade" in msg_lower or "package" in msg_lower:
                categories["dependency_changes"].append(item)
            else:
                categories["improvements"].append(item)

        # 2. File-Based Inference Safeguards
        dep_files = [f for f in files_changed if os.path.basename(f).lower() in ("package.json", "requirements.txt", "pyproject.toml", "pubspec.yaml")]
        if dep_files and not categories["dependency_changes"]:
            categories["dependency_changes"].append({
                "summary": f"Updated project dependency manifests ({', '.join([os.path.basename(f) for f in dep_files])}).",
                "evidence": f"Changed manifest files: {dep_files}",
                "confidence": 0.85,
                "source_commits": [],
                "source_files": dep_files,
            })

        db_files = [f for f in files_changed if "migration" in f.lower() or f.endswith(".sql")]
        if db_files and not categories["breaking_changes"]:
            categories["breaking_changes"].append({
                "summary": f"Database schema migration changes in {len(db_files)} migration file(s).",
                "evidence": f"Migration files: {db_files}",
                "confidence": 0.85,
                "source_commits": [],
                "source_files": db_files,
            })

        return categories

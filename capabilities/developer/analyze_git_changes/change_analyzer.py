import logging
from typing import Any, Dict, List, Tuple

logger = logging.getLogger("AURA.Capabilities.GitAnalysis.ChangeAnalyzer")


class ChangeAnalyzer:
    def analyze_domain_impacts(
        self,
        categories: Dict[str, List[str]],
        diff_text: str,
        security_findings: List[Dict[str, Any]],
        lines_changed_total: int,
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]], str]:
        dep_changes: List[Dict[str, Any]] = []
        api_changes: List[Dict[str, Any]] = []
        db_changes: List[Dict[str, Any]] = []

        deps = categories.get("dependency", []) + categories.get("lockfile", [])
        for f in deps:
            dep_changes.append({"file": f, "type": "manifest_update" if "lock" not in f else "lockfile_update"})

        dbs = categories.get("database_migration", [])
        for f in dbs:
            db_changes.append({"file": f, "type": "schema_migration"})

        for line in diff_text.splitlines():
            if line.startswith("+") and not line.startswith("+++"):
                line_str = line[1:].strip()
                if any(kw in line_str for kw in ("@app.get", "@app.post", "@router.", "class ", "def ", "function ", "export ")):
                    if len(api_changes) < 5:
                        api_changes.append({"definition": line_str[:80], "type": "api_definition_added"})

        if security_findings or any(f.get("severity") == "CRITICAL" for f in security_findings):
            risk_level = "CRITICAL"
        elif db_changes or len(dep_changes) > 2 or "environment" in categories:
            risk_level = "HIGH"
        elif len(api_changes) > 0 or lines_changed_total > 300 or "ci_cd" in categories or "infrastructure" in categories:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"

        return dep_changes, api_changes, db_changes, risk_level

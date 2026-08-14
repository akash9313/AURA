import json
import logging
import os
import uuid
from typing import Any, Dict, List, Tuple

from capabilities.developer.project_health_check.models import HealthFinding

logger = logging.getLogger("AURA.Capabilities.HealthCheck.ConfigurationChecker")


class ConfigurationChecker:
    def check_configuration(self, root_path: str, project_info: Dict[str, Any]) -> Tuple[List[HealthFinding], List[str], List[str]]:
        root_path = os.path.abspath(root_path)
        findings: List[HealthFinding] = []
        passed: List[str] = []
        skipped: List[str] = []

        if os.path.exists(os.path.join(root_path, "README.md")) or os.path.exists(os.path.join(root_path, "readme.md")):
            passed.append("README.md documentation present")
        else:
            findings.append(HealthFinding(
                finding_id=f"CFG-{uuid.uuid4().hex[:8]}",
                severity="LOW",
                category="configuration",
                title="Missing README.md Documentation",
                description="Project lacks a README.md documentation file.",
                evidence="No README.md in project root",
                recommendation="Run generate_project_readme capability.",
                confidence=0.85,
            ))

        tsconfig = os.path.join(root_path, "tsconfig.json")
        if os.path.exists(tsconfig):
            try:
                with open(tsconfig, "r", encoding="utf-8") as f:
                    json.load(f)
                passed.append("tsconfig.json is valid JSON")
            except Exception as e:
                findings.append(HealthFinding(
                    finding_id=f"CFG-{uuid.uuid4().hex[:8]}",
                    severity="HIGH",
                    category="configuration",
                    title="Malformed tsconfig.json",
                    description=f"Syntax error in TypeScript configuration file: {e}",
                    evidence="tsconfig.json parse failure",
                    recommendation="Fix tsconfig.json syntax.",
                    confidence=1.0,
                ))

        return findings, passed, skipped

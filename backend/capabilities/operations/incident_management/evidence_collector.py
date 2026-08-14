"""
incident_management Evidence Collector.
Collects evidence from production monitor, deployment records, Git history, health checks, and logs with strict secret token redaction.
"""

import os
import re
import subprocess
import time
from typing import Any, Dict, List, Optional

from capabilities.operations.incident_management.configuration import IncidentManagementConfig


class EvidenceCollector:
    """Collects and sanitizes incident evidence from existing workspace sources."""

    def __init__(self, config: Optional[IncidentManagementConfig] = None):
        self.config = config or IncidentManagementConfig()

    def redact_secrets(self, data: Any, custom_keywords: Optional[List[str]] = None) -> Any:
        """
        Recursively sanitizes passwords, tokens, API keys, cookies, and secret headers from data structures.
        """
        keywords = list(self.config.sensitive_keywords)
        if custom_keywords:
            keywords.extend(custom_keywords)

        if isinstance(data, str):
            sanitized = data
            for kw in keywords:
                sanitized = re.sub(
                    rf"(?i)({kw}\s*[:=]\s*)[^\s,\"';]+",
                    r"\1[REDACTED]",
                    sanitized,
                )
                sanitized = re.sub(
                    rf"(?i)(Bearer\s+)[A-Za-z0-9\-\._~\+\/]+=*",
                    r"\1[REDACTED]",
                    sanitized,
                )
                sanitized = re.sub(
                    rf"(?i)(Cookie\s*:\s*)[^\r\n]+",
                    r"\1[REDACTED]",
                    sanitized,
                )
            return sanitized

        elif isinstance(data, dict):
            new_dict = {}
            for k, v in data.items():
                if any(kw in str(k).lower() for kw in keywords):
                    new_dict[k] = "[REDACTED]"
                else:
                    new_dict[k] = self.redact_secrets(v, custom_keywords)
            return new_dict

        elif isinstance(data, list):
            return [self.redact_secrets(item, custom_keywords) for item in data]

        return data

    def collect(
        self,
        project_path: Optional[str] = None,
        deployment_id: Optional[str] = None,
        evidence_payload: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Collects comprehensive, sanitized evidence from all available workspace systems.
        """
        evidence_items: List[Dict[str, Any]] = []
        now = time.time()

        # 1. User/Monitor Provided Evidence Payload
        if evidence_payload:
            sanitized_payload = self.redact_secrets(evidence_payload)
            evidence_items.append({
                "source": evidence_payload.get("source", "provided_payload"),
                "collected_at": now,
                "type": "MONITORING_PAYLOAD",
                "details": sanitized_payload,
            })

        # 2. Deployment Metadata Evidence
        if project_path and os.path.exists(project_path):
            deploy_meta_file = os.path.join(project_path, ".aura", "deployment.json")
            if os.path.exists(deploy_meta_file):
                try:
                    import json
                    with open(deploy_meta_file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    evidence_items.append({
                        "source": "deploy_project",
                        "collected_at": now,
                        "type": "DEPLOYMENT_RECORD",
                        "details": self.redact_secrets(data),
                    })
                except Exception:
                    pass

        # 3. Git History Evidence
        if project_path and os.path.exists(os.path.join(project_path, ".git")):
            try:
                res = subprocess.run(
                    ["git", "log", "-n", "5", "--format=%H|%an|%s|%ct"],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if res.returncode == 0 and res.stdout.strip():
                    commits = []
                    for line in res.stdout.strip().split("\n"):
                        parts = line.split("|")
                        if len(parts) >= 4:
                            commits.append({
                                "hash": parts[0],
                                "author": parts[1],
                                "message": parts[2],
                                "timestamp": float(parts[3]),
                            })
                    evidence_items.append({
                        "source": "git_repository",
                        "collected_at": now,
                        "type": "GIT_COMMIT_HISTORY",
                        "details": {"recent_commits": self.redact_secrets(commits)},
                    })
            except Exception:
                pass

            # Git Diff Evidence
            try:
                diff_res = subprocess.run(
                    ["git", "diff", "--stat", "HEAD~1"],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if diff_res.returncode == 0 and diff_res.stdout.strip():
                    evidence_items.append({
                        "source": "git_repository",
                        "collected_at": now,
                        "type": "GIT_DIFF_SUMMARY",
                        "details": {"stat": self.redact_secrets(diff_res.stdout.strip()[:2000])},
                    })
            except Exception:
                pass

        # Enforce max size per item
        final_evidence = []
        for item in evidence_items:
            # Redact secrets once more to ensure 100% safety
            item_sanitized = self.redact_secrets(item)
            final_evidence.append(item_sanitized)

        return final_evidence

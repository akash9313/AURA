import logging
import os
import re
from typing import Any, Dict, List

logger = logging.getLogger("AURA.Capabilities.GitAnalysis.SecretDetector")


class SecretDetector:
    def scan_for_secrets(self, files: List[str], diff_text: str) -> List[Dict[str, Any]]:
        findings: List[Dict[str, Any]] = []

        for f in files:
            f_lower = f.lower()
            if os.path.basename(f_lower).startswith(".env") and not f_lower.endswith(".example"):
                findings.append({
                    "finding": "SENSITIVE_CHANGE_DETECTED",
                    "category": "environment",
                    "file": f,
                    "description": f"Commit or working tree contains active environment file '{f}'.",
                    "severity": "HIGH",
                })
            elif any(kw in f_lower for kw in ("id_rsa", "credentials.json", "private.key", "secret.json")):
                findings.append({
                    "finding": "SENSITIVE_CHANGE_DETECTED",
                    "category": "credentials_file",
                    "file": f,
                    "description": f"Commit or working tree contains sensitive key/credential file '{f}'.",
                    "severity": "CRITICAL",
                })

        secret_patterns = [
            (r"(?i)(api[_-]?key|secret[_-]?key|auth[_-]?token)\s*[:=]\s*['\"]([^'\"]+)['\"]", "Hardcoded API Key / Token"),
            (r"-----BEGIN\s+(?:RSA\s+)?PRIVATE\s+KEY-----", "PEM Private Key Header"),
            (r"(?i)password\s*[:=]\s*['\"]([^'\"]+)['\"]", "Hardcoded Password"),
        ]

        for line in diff_text.splitlines():
            if line.startswith("+") and not line.startswith("+++"):
                for pat, label in secret_patterns:
                    if re.search(pat, line):
                        findings.append({
                            "finding": "SENSITIVE_CHANGE_DETECTED",
                            "category": "hardcoded_secret",
                            "description": f"Diff contains potential {label} (value redacted for security).",
                            "severity": "CRITICAL",
                        })
                        break

        return findings

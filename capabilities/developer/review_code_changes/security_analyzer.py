import logging
import re
import uuid
from typing import Dict, List, Optional, Tuple

from capabilities.developer.review_code_changes.configuration import ReviewCodeConfig
from capabilities.developer.review_code_changes.models import ReviewFinding

logger = logging.getLogger("AURA.Capabilities.ReviewCode.SecurityAnalyzer")


class SecurityAnalyzer:
    def __init__(self, config: Optional[ReviewCodeConfig] = None):
        self.config = config or ReviewCodeConfig()

    def analyze_security(self, file_contents: Dict[str, str]) -> Tuple[List[ReviewFinding], Dict[str, int]]:
        findings: List[ReviewFinding] = []
        counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}

        for file_path, content in file_contents.items():
            lines = content.splitlines()

            for idx, line in enumerate(lines, start=1):
                secret_matched = False
                for pattern in self.config.security_patterns:
                    if secret_matched:
                        break
                    match = re.search(pattern, line)
                    if match:
                        secret_matched = True
                        raw_val = match.group(0)
                        sanitized_val = re.sub(r"=['\"][^'\"]+['\"]", "='***REDACTED***'", raw_val)
                        if "ghp_" in raw_val or "sk_live_" in raw_val:
                            sanitized_val = raw_val[:4] + "***REDACTED***"

                        findings.append(ReviewFinding(
                            finding_id=f"SEC-{uuid.uuid4().hex[:8]}",
                            severity="CRITICAL",
                            category="security",
                            title="Hardcoded Secret or API Credential",
                            description="Potential hardcoded secret or API credential detected in source code.",
                            file=file_path,
                            line=idx,
                            evidence=sanitized_val,
                            impact="Credentials exposed in repository history could lead to unauthorized system access.",
                            recommendation="Move sensitive credentials to environment variables or secret manager.",
                            confidence=0.95,
                        ))
                        counts["critical"] += 1

                if ("subprocess.run(" in line or "os.system(" in line or "exec(" in line or "eval(" in line) and "shell=True" in line:
                    findings.append(ReviewFinding(
                        finding_id=f"SEC-{uuid.uuid4().hex[:8]}",
                        severity="HIGH",
                        category="security",
                        title="Unsafe Shell Execution",
                        description="Execution of system commands with shell=True or eval/exec detected.",
                        file=file_path,
                        line=idx,
                        evidence=line.strip(),
                        impact="Potential command injection vulnerability if unvalidated inputs are passed.",
                        recommendation="Pass argument list directly without shell=True or use safe subprocess wrappers.",
                        confidence=0.90,
                    ))
                    counts["high"] += 1

                if re.search(r"SELECT\s+.*\s+FROM\s+.*(%s|\+|\.format|f['\"]|% )", line, re.IGNORECASE):
                    findings.append(ReviewFinding(
                        finding_id=f"SEC-{uuid.uuid4().hex[:8]}",
                        severity="HIGH",
                        category="security",
                        title="Potential SQL Injection",
                        description="String formatting or concatenation used in SQL query string.",
                        file=file_path,
                        line=idx,
                        evidence=line.strip(),
                        impact="SQL injection allows attackers to query or mutate unauthorized database records.",
                        recommendation="Use parameterized queries or ORM query builders.",
                        confidence=0.85,
                    ))
                    counts["high"] += 1

                if ("../" in line or "..\\" in line) and ("open(" in line or "os.path" in line or "fs.read" in line):
                    findings.append(ReviewFinding(
                        finding_id=f"SEC-{uuid.uuid4().hex[:8]}",
                        severity="MEDIUM",
                        category="security",
                        title="Potential Path Traversal",
                        description="Relative path navigation '../' detected near file system operations.",
                        file=file_path,
                        line=idx,
                        evidence=line.strip(),
                        impact="Path traversal may allow reading or writing files outside the application boundary.",
                        recommendation="Validate target paths against repository root using os.path.abspath and startswith.",
                        confidence=0.80,
                    ))
                    counts["medium"] += 1

        return findings, counts

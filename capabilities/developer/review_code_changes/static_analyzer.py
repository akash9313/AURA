import ast
import json
import logging
import re
import uuid
from typing import Any, Dict, List, Optional, Tuple

from capabilities.developer.review_code_changes.models import ReviewFinding

logger = logging.getLogger("AURA.Capabilities.ReviewCode.StaticAnalyzer")


class StaticAnalyzer:
    def analyze_static_quality(self, file_contents: Dict[str, str]) -> Tuple[List[ReviewFinding], Dict[str, Any]]:
        findings: List[ReviewFinding] = []
        stats: Dict[str, Any] = {"files_checked": len(file_contents), "syntax_valid": True, "issues_count": 0}

        for file_path, content in file_contents.items():
            lines = content.splitlines()

            if file_path.endswith(".py"):
                try:
                    ast.parse(content, filename=file_path)
                except SyntaxError as e:
                    stats["syntax_valid"] = False
                    findings.append(ReviewFinding(
                        finding_id=f"SYN-{uuid.uuid4().hex[:8]}",
                        severity="CRITICAL",
                        category="correctness",
                        title="Python Syntax Error",
                        description=f"Syntax error in Python file: {e.msg}",
                        file=file_path,
                        line=e.lineno,
                        evidence=e.text.strip() if e.text else "",
                        impact="File fails to compile or execute.",
                        recommendation="Fix Python syntax error.",
                        confidence=1.0,
                    ))

            elif file_path.endswith(".json"):
                try:
                    json.loads(content)
                except json.JSONDecodeError as e:
                    stats["syntax_valid"] = False
                    findings.append(ReviewFinding(
                        finding_id=f"SYN-{uuid.uuid4().hex[:8]}",
                        severity="CRITICAL",
                        category="correctness",
                        title="JSON Syntax Error",
                        description=f"JSON decoding error: {e.msg}",
                        file=file_path,
                        line=e.lineno,
                        evidence="",
                        impact="JSON file is invalid and will fail parsing.",
                        recommendation="Fix JSON formatting.",
                        confidence=1.0,
                    ))

            for idx, line in enumerate(lines, start=1):
                clean_line = line.strip()

                if re.match(r"^except\s*:", clean_line):
                    findings.append(ReviewFinding(
                        finding_id=f"ERR-{uuid.uuid4().hex[:8]}",
                        severity="MEDIUM",
                        category="error_handling",
                        title="Bare Exception Catch",
                        description="Bare 'except:' catches all exceptions including SystemExit and KeyboardInterrupt.",
                        file=file_path,
                        line=idx,
                        evidence=clean_line,
                        impact="May swallow unexpected runtime failures and hamper debugging.",
                        recommendation="Catch specific exceptions e.g. 'except Exception:' or 'except ValueError:'",
                        confidence=0.85,
                    ))

                if re.match(r"^catch\s*\([^\)]*\)\s*\{\s*\}", clean_line) or (clean_line.startswith("catch") and "pass" in clean_line):
                    findings.append(ReviewFinding(
                        finding_id=f"ERR-{uuid.uuid4().hex[:8]}",
                        severity="LOW",
                        category="error_handling",
                        title="Empty Exception Block",
                        description="Empty catch/except block silently swallows errors.",
                        file=file_path,
                        line=idx,
                        evidence=clean_line,
                        impact="Swallowed exceptions mask underlying system failures.",
                        recommendation="Log the error or re-throw after handling.",
                        confidence=0.80,
                    ))

                if re.search(r"/\s*0\b", clean_line):
                    findings.append(ReviewFinding(
                        finding_id=f"LOG-{uuid.uuid4().hex[:8]}",
                        severity="HIGH",
                        category="correctness",
                        title="Division by Zero Risk",
                        description="Explicit division by zero detected in mathematical expression.",
                        file=file_path,
                        line=idx,
                        evidence=clean_line,
                        impact="Causes ZeroDivisionError runtime exception.",
                        recommendation="Check denominator before division.",
                        confidence=0.90,
                    ))

        stats["issues_count"] = len(findings)
        return findings, stats

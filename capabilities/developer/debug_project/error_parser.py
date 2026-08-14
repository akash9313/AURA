import logging
import re
from typing import Optional

from capabilities.developer.debug_project.models import DiagnosticReport

logger = logging.getLogger("AURA.Capabilities.DebugProject.ErrorParser")


class ErrorParser:
    def parse_logs(self, stdout: str, stderr: str, command: str = "") -> DiagnosticReport:
        combined = f"{stdout}\n{stderr}".strip()

        py_imp_match = re.search(r"ModuleNotFoundError:\s+No module named ['\"]([^'\"]+)['\"]", combined)
        if py_imp_match:
            mod_name = py_imp_match.group(1)
            file_match = re.search(r'File "([^"]+)", line (\d+)', combined)
            return DiagnosticReport(
                error_type="missing_dependency",
                message=f"ModuleNotFoundError: No module named '{mod_name}'",
                file_path=file_match.group(1) if file_match else None,
                line_number=int(file_match.group(2)) if file_match else None,
                stack_trace=combined,
                command=command,
                likely_root_cause=f"Python dependency or module '{mod_name}' is not installed or import path is incorrect.",
                confidence_score=0.90,
            )

        py_syn_match = re.search(r"SyntaxError:\s+(.+)", combined)
        if py_syn_match:
            msg = py_syn_match.group(1)
            file_match = re.search(r'File "([^"]+)", line (\d+)', combined)
            return DiagnosticReport(
                error_type="syntax_error",
                message=f"SyntaxError: {msg}",
                file_path=file_match.group(1) if file_match else None,
                line_number=int(file_match.group(2)) if file_match else None,
                stack_trace=combined,
                command=command,
                likely_root_cause=f"Python syntax error in file at line {file_match.group(2) if file_match else 'unknown'}.",
                confidence_score=0.95,
            )

        js_mod_match = re.search(r"Cannot find module ['\"]([^'\"]+)['\"]", combined)
        if js_mod_match:
            mod_name = js_mod_match.group(1)
            file_match = re.search(r"at\s+.*\(([^:]+):(\d+):(\d+)\)", combined)
            return DiagnosticReport(
                error_type="missing_dependency",
                message=f"Cannot find module '{mod_name}'",
                file_path=file_match.group(1) if file_match else None,
                line_number=int(file_match.group(2)) if file_match else None,
                column_number=int(file_match.group(3)) if file_match else None,
                stack_trace=combined,
                command=command,
                likely_root_cause=f"Node.js module '{mod_name}' missing from package.json or node_modules.",
                confidence_score=0.90,
            )

        ts_match = re.search(r"([^\s:]+):(\d+):(\d+)\s+-\s+error\s+(TS\d+):\s+(.+)", combined)
        if ts_match:
            f_path, line_no, col_no, ts_code, msg = ts_match.groups()
            return DiagnosticReport(
                error_type="typescript_error",
                message=f"{ts_code}: {msg}",
                file_path=f_path,
                line_number=int(line_no),
                column_number=int(col_no),
                stack_trace=combined,
                command=command,
                likely_root_cause=f"TypeScript type error {ts_code} in {f_path}:{line_no}.",
                confidence_score=0.88,
            )

        if "eaddrinuse" in combined.lower() or "address already in use" in combined.lower():
            port_match = re.search(r"port\s+(\d+)", combined, re.IGNORECASE)
            port_no = int(port_match.group(1)) if port_match else 3000
            return DiagnosticReport(
                error_type="port_conflict",
                message=f"Address already in use on port {port_no}",
                command=command,
                likely_root_cause=f"Port {port_no} is currently occupied by another active process.",
                confidence_score=0.95,
            )

        return DiagnosticReport(
            error_type="runtime_error",
            message=combined[:200] if combined else "Unknown startup error",
            stack_trace=combined,
            command=command,
            likely_root_cause="Generic application execution failure.",
            confidence_score=0.50,
        )

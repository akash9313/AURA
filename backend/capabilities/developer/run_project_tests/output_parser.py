"""
Output Parser for run_project_tests capability.
Parses stdout/stderr test runner outputs for unittest, pytest, jest, and npm test to extract test metrics and failures.
"""

import logging
import re
from typing import Any, Dict, List, Tuple

from capabilities.developer.run_project_tests.models import TestFailureDetail

logger = logging.getLogger("AURA.Capabilities.RunTests.OutputParser")


class TestOutputParser:
    """
    Parses test runner output streams.
    """

    def parse_output(self, stdout: str, stderr: str, exit_code: int) -> Tuple[Dict[str, int], List[TestFailureDetail]]:
        """
        Parse stdout and stderr for test metrics.

        Returns:
            Tuple of (counts_dict, failure_details_list).
        """
        combined = stdout + "\n" + stderr
        counts = {"discovered": 0, "run": 0, "passed": 0, "failed": 0, "skipped": 0}
        failures: List[TestFailureDetail] = []

        # 1. Parse Python unittest output ("Ran X tests in Ys", "FAILED (failures=1, errors=2)")
        ran_match = re.search(r"Ran\s+(\d+)\s+tests?", combined)
        if ran_match:
            counts["run"] = int(ran_match.group(1))
            counts["discovered"] = counts["run"]

            fail_match = re.search(r"FAILED\s*\(([^)]+)\)", combined)
            if fail_match:
                fail_str = fail_match.group(1)
                num_failures = 0
                for item in fail_str.split(","):
                    if "=" in item:
                        k, v = item.strip().split("=")
                        if k in ("failures", "errors"):
                            num_failures += int(v)
                counts["failed"] = num_failures
                counts["passed"] = max(0, counts["run"] - counts["failed"])
            else:
                counts["passed"] = counts["run"]

        # 2. Parse pytest output ("X passed, Y failed, Z skipped in 0.05s")
        pytest_match = re.search(r"(\d+)\s+passed", combined)
        if pytest_match:
            counts["passed"] = int(pytest_match.group(1))
            fail_match = re.search(r"(\d+)\s+failed", combined)
            if fail_match:
                counts["failed"] = int(fail_match.group(1))
            skip_match = re.search(r"(\d+)\s+skipped", combined)
            if skip_match:
                counts["skipped"] = int(skip_match.group(1))
            counts["run"] = counts["passed"] + counts["failed"] + counts["skipped"]
            counts["discovered"] = counts["run"]

        # 3. Parse Jest / Vitest output ("Tests: 1 failed, 3 passed, 4 total")
        jest_match = re.search(r"Tests:\s*(?:(\d+)\s+failed,?\s*)?(?:(\d+)\s+passed,?\s*)?(\d+)\s+total", combined)
        if jest_match:
            if jest_match.group(1):
                counts["failed"] = int(jest_match.group(1))
            if jest_match.group(2):
                counts["passed"] = int(jest_match.group(2))
            counts["run"] = int(jest_match.group(3))
            counts["discovered"] = counts["run"]

        # Fallback if no regex match and exit_code != 0
        if counts["run"] == 0:
            if exit_code == 0:
                counts["passed"] = 1
                counts["run"] = 1
                counts["discovered"] = 1
            else:
                counts["failed"] = 1
                counts["run"] = 1
                counts["discovered"] = 1

        # Extract failure blocks
        if counts["failed"] > 0:
            failures = self._extract_failure_details(combined)

        return counts, failures

    def _extract_failure_details(self, text: str) -> List[TestFailureDetail]:
        details: List[TestFailureDetail] = []
        lines = text.splitlines()

        for idx, line in enumerate(lines):
            if line.startswith("FAIL:") or line.startswith("ERROR:") or line.startswith("FAILED "):
                name = line.split(":", 1)[-1].strip() if ":" in line else line.strip()
                err_msg = ""
                if idx + 1 < len(lines):
                    err_msg = lines[idx + 1].strip()
                details.append(TestFailureDetail(
                    test_name=name,
                    failure_type="TestFailure",
                    error_message=err_msg,
                    stack_trace=line,
                ))

        return details

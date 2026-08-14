"""
Command Resolver for run_project_tests capability.
Safely constructs command arguments array for process execution without arbitrary shell evaluation.
"""

import logging
import sys
from typing import Any, Dict, List, Optional

logger = logging.getLogger("AURA.Capabilities.RunTests.CommandResolver")


class CommandResolver:
    """
    Resolves safe test execution command arguments array.
    """

    def resolve_test_command(
        self,
        root_path: str,
        test_setup: Dict[str, Any],
        test_scope: str = "all",
        specific_files: Optional[List[str]] = None,
        changed_files: Optional[List[str]] = None,
    ) -> List[str]:
        """
        Build command list.

        Returns:
            List of command arguments string.
        """
        tf = test_setup.get("test_framework", "unittest")
        python_executable = sys.executable

        # 1. Target Files / Specific Files Resolution
        target_files = specific_files or changed_files or []

        # 2. Python (pytest / unittest)
        if tf == "pytest":
            cmd = [python_executable, "-m", "pytest"]
            if target_files:
                cmd.extend(target_files)
            return cmd
        elif tf == "unittest":
            cmd = [python_executable, "-m", "unittest"]
            if target_files:
                cmd.extend(target_files)
            else:
                cmd.extend(["discover", "-s", ".", "-p", "test_*.py"])
            return cmd

        # 3. Node.js (jest / vitest / npm test)
        elif tf in ("jest", "vitest", "npm_test", "mocha"):
            if target_files and tf in ("jest", "vitest"):
                return ["npx", tf] + target_files
            return ["npm", "test"]

        # 4. Flutter
        elif tf == "flutter_test":
            cmd = ["flutter", "test"]
            if target_files:
                cmd.extend(target_files)
            return cmd

        # 5. Java Maven / Gradle
        elif tf == "junit":
            return ["mvn", "test"]
        elif tf == "gradle_test":
            return ["gradle", "test"]

        # Default Fallback
        return [python_executable, "-m", "unittest", "discover"]

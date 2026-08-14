import logging
import sys
from typing import Any, Dict, List, Optional

logger = logging.getLogger("AURA.Capabilities.RunTests.CommandResolver")


class CommandResolver:
    def resolve_test_command(
        self,
        root_path: str,
        test_setup: Dict[str, Any],
        test_scope: str = "all",
        specific_files: Optional[List[str]] = None,
        changed_files: Optional[List[str]] = None,
    ) -> List[str]:
        tf = test_setup.get("test_framework", "unittest")
        python_executable = sys.executable

        target_files = specific_files or changed_files or []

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

        elif tf in ("jest", "vitest", "npm_test", "mocha"):
            if target_files and tf in ("jest", "vitest"):
                return ["npx", tf] + target_files
            return ["npm", "test"]

        elif tf == "flutter_test":
            cmd = ["flutter", "test"]
            if target_files:
                cmd.extend(target_files)
            return cmd

        elif tf == "junit":
            return ["mvn", "test"]
        elif tf == "gradle_test":
            return ["gradle", "test"]

        return [python_executable, "-m", "unittest", "discover"]

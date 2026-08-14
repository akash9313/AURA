"""
Build Runner for deploy_project capability.
Detects project build scripts (e.g. npm run build) and executes build validation prior to deployment.
"""

import asyncio
import json
import logging
import os
import subprocess
import time
from typing import Optional, Tuple

logger = logging.getLogger("AURA.Capabilities.DeployProject.BuildRunner")


class BuildRunner:
    """
    Executes local project build validation.
    """

    async def run_build_validation(self, root_path: str) -> Tuple[bool, float, str]:
        """
        Detect and run project build command.

        Returns:
            Tuple of (success_bool, build_duration_sec, output_log).
        """
        root_path = os.path.abspath(root_path)
        start_time = time.time()

        pkg_json_path = os.path.join(root_path, "package.json")
        if not os.path.exists(pkg_json_path):
            logger.info(f"No package.json found in '{root_path}'. Skipping npm build validation.")
            return True, 0.0, "No package.json build script required."

        build_cmd: Optional[str] = None
        try:
            with open(pkg_json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                scripts = data.get("scripts", {})
                if "build" in scripts:
                    build_cmd = "npm run build"
        except Exception as e:
            logger.warning(f"Failed to parse package.json build script: {e}")

        if not build_cmd:
            logger.info("No 'build' script defined in package.json. Skipping build step.")
            return True, 0.0, "No build script defined."

        logger.info(f"Executing build validation command '{build_cmd}' in '{root_path}'...")
        loop = asyncio.get_running_loop()

        try:
            res = await loop.run_in_executor(
                None,
                lambda: subprocess.run(
                    build_cmd,
                    shell=True,
                    cwd=root_path,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
            )
            duration = time.time() - start_time
            output = (res.stdout + "\n" + res.stderr).strip()

            if res.returncode == 0:
                logger.info(f"Build validation succeeded in {duration:.2f}s!")
                return True, duration, output
            else:
                logger.error(f"Build validation failed with exit code {res.returncode}: {output}")
                return False, duration, output

        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"Build validation execution failed: {e}")
            return False, duration, str(e)

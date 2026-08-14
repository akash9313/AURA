import asyncio
import json
import logging
import os
import subprocess
import time
from typing import Optional, Tuple

logger = logging.getLogger("AURA.Capabilities.DeployProject.BuildRunner")


class BuildRunner:
    async def run_build_validation(self, root_path: str) -> Tuple[bool, float, str]:
        root_path = os.path.abspath(root_path)
        start_time = time.time()

        pkg_json_path = os.path.join(root_path, "package.json")
        if not os.path.exists(pkg_json_path):
            return True, 0.0, "No package.json build script required."

        build_cmd: Optional[str] = None
        try:
            with open(pkg_json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                scripts = data.get("scripts", {})
                if "build" in scripts:
                    build_cmd = "npm run build"
        except Exception:
            pass

        if not build_cmd:
            return True, 0.0, "No build script defined."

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
                return True, duration, output
            else:
                return False, duration, output

        except Exception as e:
            duration = time.time() - start_time
            return False, duration, str(e)

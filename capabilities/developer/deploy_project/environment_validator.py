import logging
import os
import re
from typing import List, Tuple

logger = logging.getLogger("AURA.Capabilities.DeployProject.EnvValidator")


class EnvironmentValidator:
    def validate_environment(self, root_path: str) -> Tuple[bool, List[str]]:
        root_path = os.path.abspath(root_path)
        missing_vars: List[str] = []

        for example_file in [".env.example", ".env.template"]:
            f_path = os.path.join(root_path, example_file)
            if os.path.exists(f_path):
                try:
                    with open(f_path, "r", encoding="utf-8") as f:
                        for line in f:
                            line = line.strip()
                            if line and not line.startswith("#") and "=" in line:
                                var_name = line.split("=")[0].strip()
                                if var_name and not os.environ.get(var_name):
                                    if not self._check_var_in_local_env(root_path, var_name):
                                        missing_vars.append(var_name)
                except Exception:
                    pass

        is_valid = (len(missing_vars) == 0)
        return is_valid, missing_vars

    def _check_var_in_local_env(self, root_path: str, var_name: str) -> bool:
        local_env = os.path.join(root_path, ".env")
        if os.path.exists(local_env):
            try:
                with open(local_env, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and line.startswith(f"{var_name}="):
                            return True
            except Exception:
                pass
        return False

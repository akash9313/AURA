"""
Environment Validator for deploy_project capability.
Detects required environment variable requirements from project configurations without logging secret values.
"""

import logging
import os
import re
from typing import List, Tuple

logger = logging.getLogger("AURA.Capabilities.DeployProject.EnvValidator")


class EnvironmentValidator:
    """
    Validates required project environment variables.
    """

    def validate_environment(self, root_path: str) -> Tuple[bool, List[str]]:
        """
        Detect missing required environment variables without reading or printing secret values.

        Returns:
            Tuple of (is_valid_bool, missing_variable_names_list).
        """
        root_path = os.path.abspath(root_path)
        missing_vars: List[str] = []

        # Check .env.example or .env.template
        for example_file in [".env.example", ".env.template"]:
            f_path = os.path.join(root_path, example_file)
            if os.path.exists(f_path):
                try:
                    with open(f_path, "r", encoding="utf-8") as f:
                        for line in f.splitlines() if isinstance(f, str) else f:
                            line = line.strip()
                            if line and not line.startswith("#") and "=" in line:
                                var_name = line.split("=")[0].strip()
                                # Check if variable name exists in process environment or local .env
                                if var_name and not os.environ.get(var_name):
                                    # If not in process env, check local .env without logging value
                                    if not self._check_var_in_local_env(root_path, var_name):
                                        missing_vars.append(var_name)
                except Exception as e:
                    logger.warning(f"Error inspecting '{example_file}': {e}")

        is_valid = (len(missing_vars) == 0)
        if missing_vars:
            logger.warning(f"Missing required environment variables for deployment: {missing_vars}")
        else:
            logger.info("Environment variable validation passed cleanly.")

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

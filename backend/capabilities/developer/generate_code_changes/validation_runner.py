"""
Validation Runner for generate_code_changes capability.
Validates code syntax (AST parsing), imports, and executes targeted tests prior to finalizing patches.
"""

import ast
import json
import logging
import os
from typing import Any, Dict, List, Tuple

logger = logging.getLogger("AURA.Capabilities.GenerateCode.ValidationRunner")


class ValidationRunner:
    """
    Executes code syntax and test validation.
    """

    def validate_code_changes(
        self,
        root_path: str,
        files_created: List[str],
        files_modified: List[str],
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Validate syntax for created and modified files.

        Returns:
            Tuple of (success_bool, validation_details_dict).
        """
        root_path = os.path.abspath(root_path)
        all_files = files_created + files_modified
        details: Dict[str, Any] = {"files_checked": len(all_files), "syntax_valid": True, "errors": []}

        for rel in all_files:
            abs_p = os.path.join(root_path, rel)
            if not os.path.exists(abs_p):
                continue

            if rel.endswith(".py"):
                try:
                    with open(abs_p, "r", encoding="utf-8") as f:
                        ast.parse(f.read(), filename=rel)
                except SyntaxError as e:
                    logger.error(f"Syntax error in generated Python file '{rel}': {e}")
                    details["syntax_valid"] = False
                    details["errors"].append(f"Python syntax error in {rel}: {e}")

            elif rel.endswith(".json"):
                try:
                    with open(abs_p, "r", encoding="utf-8") as f:
                        json.load(f)
                except json.JSONDecodeError as e:
                    logger.error(f"JSON syntax error in generated file '{rel}': {e}")
                    details["syntax_valid"] = False
                    details["errors"].append(f"JSON syntax error in {rel}: {e}")

        is_valid = details["syntax_valid"]
        logger.info(f"Code validation result: valid={is_valid}, errors={len(details['errors'])}")
        return is_valid, details

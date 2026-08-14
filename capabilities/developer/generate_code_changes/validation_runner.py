import ast
import json
import logging
import os
from typing import Any, Dict, List, Tuple

logger = logging.getLogger("AURA.Capabilities.GenerateCode.ValidationRunner")


class ValidationRunner:
    def validate_code_changes(
        self,
        root_path: str,
        files_created: List[str],
        files_modified: List[str],
    ) -> Tuple[bool, Dict[str, Any]]:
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
                    details["syntax_valid"] = False
                    details["errors"].append(f"Python syntax error in {rel}: {e}")

            elif rel.endswith(".json"):
                try:
                    with open(abs_p, "r", encoding="utf-8") as f:
                        json.load(f)
                except json.JSONDecodeError as e:
                    details["syntax_valid"] = False
                    details["errors"].append(f"JSON syntax error in {rel}: {e}")

        is_valid = details["syntax_valid"]
        return is_valid, details

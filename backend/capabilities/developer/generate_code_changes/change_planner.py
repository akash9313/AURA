"""
Change Planner for generate_code_changes capability.
Generates structured architectural ChangePlan before patch generation.
"""

import logging
from typing import Any, Dict, List, Tuple

from capabilities.developer.generate_code_changes.models import ChangePlan

logger = logging.getLogger("AURA.Capabilities.GenerateCode.ChangePlanner")


class ChangePlanner:
    """
    Constructs structured ChangePlan.
    """

    def create_change_plan(
        self,
        prompt: str,
        architecture: Dict[str, Any],
        files_to_create: List[str],
        files_to_modify: List[str],
    ) -> ChangePlan:
        """
        Build ChangePlan.

        Returns:
            ChangePlan object.
        """
        deps_required: List[str] = []
        prompt_lower = prompt.lower()

        # Check if external dependencies might be required
        if "axios" in prompt_lower:
            deps_required.append("axios")
        elif "stripe" in prompt_lower:
            deps_required.append("stripe")

        risk = "low"
        if len(files_to_create) + len(files_to_modify) > 3 or deps_required:
            risk = "medium"

        confidence = 0.95
        if not prompt or len(prompt.strip()) < 5:
            confidence = 0.40  # Ambiguous prompt

        plan = ChangePlan(
            goal=prompt,
            files_to_create=files_to_create,
            files_to_modify=files_to_modify,
            files_to_delete=[],
            dependencies_required=deps_required,
            architecture_impact="minimal",
            risk_level=risk,
            confidence=confidence,
        )

        logger.info(f"ChangePlan created for '{prompt}': Risk={risk}, Confidence={confidence}, Files={len(files_to_create) + len(files_to_modify)}")
        return plan

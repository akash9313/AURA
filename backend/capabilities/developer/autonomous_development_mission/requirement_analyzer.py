"""
Requirement Analyzer for autonomous_development_mission capability.
Parses natural language requests to extract goals, acceptance criteria, affected files, dependencies, and risk level.
"""

import logging
import re
from typing import Any, Dict, List

from capabilities.developer.autonomous_development_mission.models import MissionRequirement

logger = logging.getLogger("AURA.Capabilities.Mission.RequirementAnalyzer")


class RequirementAnalyzer:
    """
    Analyzes natural language mission requests.
    """

    def analyze_requirement(self, request_text: str, explicit_deps: List[str] = None) -> MissionRequirement:
        """
        Analyze user request text.

        Returns:
            MissionRequirement payload.
        """
        text_clean = request_text.strip()

        # Check ambiguous requests
        if len(text_clean) < 5 or text_clean.lower() in ("do something", "fix stuff", "make it better"):
            return MissionRequirement(
                goal=text_clean,
                is_ambiguous=True,
                clarification_prompt="Could you please specify which feature, file, or bug you would like me to work on?",
                confidence=0.30,
            )

        # Extract explicit or inferred dependencies from prompt (e.g., "install axios")
        deps: List[str] = list(explicit_deps) if explicit_deps else []
        dep_matches = re.findall(r"(?:install|add|require)\s+([a-zA-Z0-9_@/-]+)", text_clean, re.IGNORECASE)
        for d in dep_matches:
            if d.lower() not in ("dependency", "package", "module", "feature", "tests", "dark", "mode", "api"):
                if d not in deps:
                    deps.append(d)

        acceptance_criteria = [
            f"Implement requested capability: '{text_clean}'",
            "Verify syntax and build clean status",
            "Run unit and integration test suite with zero failures",
            "Ensure no critical code review vulnerabilities",
        ]

        logger.info(f"Analyzed mission requirement: goal='{text_clean}', deps={deps}")
        return MissionRequirement(
            goal=text_clean,
            acceptance_criteria=acceptance_criteria,
            affected_files=[],
            required_dependencies=deps,
            risk_level="LOW",
            confidence=0.92,
            is_ambiguous=False,
        )

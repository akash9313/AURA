"""
generate_project_readme Capability Configuration.
Defines README generation rules, maximum inspection limits, and secret scanning policies.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class GenerateReadmeConfig:
    """Configuration parameters for generate_project_readme capability."""
    default_filename: str = "README.md"
    max_files_analyzed: int = 50
    secret_scan_enabled: bool = True
    preserve_existing_sections: bool = True
    standard_sections: List[str] = field(default_factory=lambda: [
        "Overview",
        "Tech Stack",
        "Project Structure",
        "Prerequisites",
        "Installation",
        "Environment Variables",
        "Available Scripts",
        "License",
    ])

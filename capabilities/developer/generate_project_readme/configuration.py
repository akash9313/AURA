from dataclasses import dataclass, field
from typing import List


@dataclass
class GenerateReadmeConfig:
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

"""
generate_code_changes Capability Configuration.
Defines confidence thresholds, protected file patterns, and risk policies.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class GenerateCodeConfig:
    """Configuration parameters for generate_code_changes capability."""
    confidence_threshold: float = 0.65
    auto_confirm_low_risk: bool = True
    create_local_backups: bool = True
    protected_file_patterns: List[str] = field(default_factory=lambda: [
        r"^\.env(\..+)?$",
        r".*credentials.*",
        r".*id_rsa.*",
        r".*\.pem$",
        r".*\.key$",
        r".*secrets\..*",
        r"^\.git/.*",
    ])

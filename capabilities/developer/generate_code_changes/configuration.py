from dataclasses import dataclass, field
from typing import List


@dataclass
class GenerateCodeConfig:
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

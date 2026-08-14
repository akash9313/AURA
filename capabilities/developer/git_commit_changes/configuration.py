from dataclasses import dataclass, field
from typing import List


@dataclass
class GitCommitConfig:
    allow_auto_message: bool = True
    default_commit_policy: str = "confirm_on_sensitive"

    sensitive_file_patterns: List[str] = field(default_factory=lambda: [
        r"^\.env(\..+)?$",
        r".*credentials.*",
        r".*id_rsa.*",
        r".*\.pem$",
        r".*\.key$",
        r".*secrets\..*",
        r".*password.*",
        r".*private_key.*",
    ])

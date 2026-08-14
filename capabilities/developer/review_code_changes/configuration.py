from dataclasses import dataclass, field
from typing import List


@dataclass
class ReviewCodeConfig:
    confidence_threshold: float = 0.70
    max_findings: int = 50
    redact_secrets: bool = True
    security_patterns: List[str] = field(default_factory=lambda: [
        r"ghp_[a-zA-Z0-9]{20,60}",
        r"sk_live_[a-zA-Z0-9]{20,60}",
        r"-----BEGIN (RSA|OPENSSH|EC|PRIVATE) KEY-----",
        r"(?i)password\s*=\s*['\"][^'\"]{8,}['\"]",
        r"(?i)api[_-]?(key|token|secret)\s*=\s*['\"][^'\"]{8,}['\"]",
    ])

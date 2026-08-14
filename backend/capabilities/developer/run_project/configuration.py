"""
run_project Capability Configuration.
Configures framework default ports, timeouts, allowlisted command execution policies, and retries.
"""

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class RunProjectConfig:
    """Configuration parameters for run_project capability."""
    startup_timeout_sec: float = 30.0
    readiness_timeout_sec: float = 15.0
    max_retries: int = 3
    stdout_max_lines: int = 50
    stderr_max_lines: int = 50

    framework_default_ports: Dict[str, int] = field(default_factory=lambda: {
        "nextjs": 3000,
        "react": 3000,
        "javascript": 3000,
        "node": 3000,
        "vite": 5173,
        "vue": 8080,
        "angular": 4200,
        "flask": 5000,
        "fastapi": 8000,
        "django": 8000,
        "springboot": 8080,
    })

    allowlisted_command_prefixes: List[str] = field(default_factory=lambda: [
        "npm", "yarn", "pnpm", "bun",
        "python", "python3", "pytest", "uvicorn", "flask", "django-admin",
        "flutter", "dart",
        "mvn", "mvnw", "gradle", "gradlew",
        "make", "cmake",
    ])

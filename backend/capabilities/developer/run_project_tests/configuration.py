"""
run_project_tests Capability Configuration.
Defines timeout limits, buffer limits, and default test settings.
"""

from dataclasses import dataclass, field


@dataclass
class RunTestsConfig:
    """Configuration parameters for run_project_tests capability."""
    default_timeout: int = 300
    max_output_kb: int = 1024
    parse_coverage_if_available: bool = True

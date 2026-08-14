from dataclasses import dataclass, field


@dataclass
class RunTestsConfig:
    default_timeout: int = 300
    max_output_kb: int = 1024
    parse_coverage_if_available: bool = True

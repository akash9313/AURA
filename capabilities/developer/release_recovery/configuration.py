from dataclasses import dataclass, field


@dataclass
class ReleaseRecoveryConfig:
    default_strategy: str = "ROLLBACK_DEPLOYMENT"
    require_confirmation: bool = True
    max_execution_time: int = 60

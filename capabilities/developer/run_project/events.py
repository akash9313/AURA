from enum import Enum


class RunProjectEvent(Enum):
    CAPABILITY_STARTED = "capability_started"
    PROJECT_ANALYSIS_STARTED = "project_analysis_started"
    PROJECT_ANALYZED = "project_analyzed"
    RUN_COMMAND_RESOLVED = "run_command_resolved"
    PROCESS_STARTED = "process_started"
    PROJECT_STARTUP_PROGRESS = "project_startup_progress"
    PROJECT_READY = "project_ready"
    PROJECT_STARTUP_FAILED = "project_startup_failed"
    PROJECT_PROCESS_CRASHED = "project_process_crashed"
    PROJECT_STOPPED = "project_stopped"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

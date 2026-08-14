"""
project_health_check Capability Events.
Published to EventBus during health assessment analysis, scoring, and report generation lifecycle.
"""

from enum import Enum


class HealthCheckEvent(Enum):
    """Event definitions for project_health_check capability."""
    CAPABILITY_STARTED = "capability_started"
    PROJECT_ANALYSIS_STARTED = "project_analysis_started"
    PROJECT_ANALYZED = "project_analyzed"
    DEPENDENCY_CHECK_STARTED = "dependency_check_started"
    CONFIGURATION_CHECK_STARTED = "configuration_check_started"
    TEST_HEALTH_CHECK_STARTED = "test_health_check_started"
    BUILD_HEALTH_CHECK_STARTED = "build_health_check_started"
    SECURITY_CHECK_STARTED = "security_check_started"
    HEALTH_SCORE_CALCULATED = "health_score_calculated"
    HEALTH_REPORT_GENERATED = "health_report_generated"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

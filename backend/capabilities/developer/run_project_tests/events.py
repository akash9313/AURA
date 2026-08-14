"""
run_project_tests Capability Events.
Published to EventBus during test discovery, process execution, parsing, and verification lifecycle.
"""

from enum import Enum


class RunTestsEvent(Enum):
    """Event definitions for run_project_tests capability."""
    CAPABILITY_STARTED = "capability_started"
    TEST_DISCOVERY_STARTED = "test_discovery_started"
    TEST_FRAMEWORK_DETECTED = "test_framework_detected"
    TEST_SCOPE_SELECTED = "test_scope_selected"
    TEST_STARTED = "test_started"
    TEST_PROGRESS = "test_progress"
    TEST_FAILED = "test_failed"
    TEST_COMPLETED = "test_completed"
    TEST_ANALYSIS_COMPLETED = "test_analysis_completed"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

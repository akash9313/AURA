"""
debug_project Capability Events.
Published to EventBus during debug_project capability execution lifecycle.
"""

from enum import Enum


class DebugProjectEvent(Enum):
    """Event definitions for debug_project capability."""
    CAPABILITY_STARTED = "capability_started"
    PROJECT_ANALYSIS_STARTED = "project_analysis_started"
    DIAGNOSTIC_CREATED = "diagnostic_created"
    ROOT_CAUSE_IDENTIFIED = "root_cause_identified"
    FIX_PLAN_CREATED = "fix_plan_created"
    FIX_APPROVAL_REQUIRED = "fix_approval_required"
    PATCH_APPLIED = "patch_applied"
    PATCH_REVERTED = "patch_reverted"
    TEST_STARTED = "test_started"
    TEST_COMPLETED = "test_completed"
    FIX_VERIFIED = "fix_verified"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

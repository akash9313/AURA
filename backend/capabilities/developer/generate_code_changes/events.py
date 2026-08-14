"""
generate_code_changes Capability Events.
Published to EventBus during code change generation and patch application workflow execution lifecycle.
"""

from enum import Enum


class GenerateCodeEvent(Enum):
    """Event definitions for generate_code_changes capability."""
    CAPABILITY_STARTED = "capability_started"
    PROJECT_ANALYSIS_STARTED = "project_analysis_started"
    PROJECT_ANALYZED = "project_analyzed"
    CHANGE_PLAN_CREATED = "change_plan_created"
    PATCH_GENERATION_STARTED = "patch_generation_started"
    PATCH_GENERATED = "patch_generated"
    CHANGE_CONFIRMATION_REQUIRED = "change_confirmation_required"
    PATCH_APPLIED = "patch_applied"
    VALIDATION_STARTED = "validation_started"
    TEST_STARTED = "test_started"
    TEST_COMPLETED = "test_completed"
    BUILD_STARTED = "build_started"
    BUILD_COMPLETED = "build_completed"
    PATCH_REVERTED = "patch_reverted"
    CHANGE_VERIFIED = "change_verified"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

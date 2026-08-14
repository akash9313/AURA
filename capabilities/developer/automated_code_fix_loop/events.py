from enum import Enum


class FixLoopEvent(Enum):
    CAPABILITY_STARTED = "capability_started"
    BASELINE_ANALYSIS_STARTED = "baseline_analysis_started"
    BASELINE_ESTABLISHED = "baseline_established"
    REPAIR_ATTEMPT_STARTED = "repair_attempt_started"
    DIAGNOSIS_COMPLETED = "diagnosis_completed"
    FIX_PLAN_CREATED = "fix_plan_created"
    SNAPSHOT_CREATED = "snapshot_created"
    PATCH_APPLIED = "patch_applied"
    REVIEW_STARTED = "review_started"
    REVIEW_COMPLETED = "review_completed"
    VALIDATION_STARTED = "validation_started"
    VALIDATION_COMPLETED = "validation_completed"
    REGRESSION_DETECTED = "regression_detected"
    ROLLBACK_STARTED = "rollback_started"
    ROLLBACK_COMPLETED = "rollback_completed"
    REPAIR_SUCCEEDED = "repair_succeeded"
    REPAIR_ATTEMPT_FAILED = "repair_attempt_failed"
    MANUAL_REVIEW_REQUIRED = "manual_review_required"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

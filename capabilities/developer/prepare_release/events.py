from enum import Enum


class PrepareReleaseEvent(Enum):
    CAPABILITY_STARTED = "capability_started"
    RELEASE_ANALYSIS_STARTED = "release_analysis_started"
    VERSION_ANALYSIS_STARTED = "version_analysis_started"
    VERSION_PROPOSED = "version_proposed"
    RELEASE_VALIDATION_STARTED = "release_validation_started"
    TEST_VALIDATION_STARTED = "test_validation_started"
    TEST_VALIDATION_COMPLETED = "test_validation_completed"
    BUILD_VALIDATION_STARTED = "build_validation_started"
    BUILD_VALIDATION_COMPLETED = "build_validation_completed"
    RELEASE_NOTES_GENERATED = "release_notes_generated"
    RELEASE_BLOCKER_DETECTED = "release_blocker_detected"
    RELEASE_CANDIDATE_CREATED = "release_candidate_created"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

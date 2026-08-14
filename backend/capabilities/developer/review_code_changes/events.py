"""
review_code_changes Capability Events.
Published to EventBus during code review analysis workflow execution lifecycle.
"""

from enum import Enum


class ReviewCodeEvent(Enum):
    """Event definitions for review_code_changes capability."""
    CAPABILITY_STARTED = "capability_started"
    REVIEW_SCOPE_RESOLVED = "review_scope_resolved"
    FILES_ANALYZED = "files_analyzed"
    STATIC_ANALYSIS_STARTED = "static_analysis_started"
    STATIC_ANALYSIS_COMPLETED = "static_analysis_completed"
    SECURITY_ANALYSIS_STARTED = "security_analysis_started"
    SECURITY_ANALYSIS_COMPLETED = "security_analysis_completed"
    FINDING_CREATED = "finding_created"
    REVIEW_COMPLETED = "review_completed"
    CAPABILITY_FAILED = "capability_failed"

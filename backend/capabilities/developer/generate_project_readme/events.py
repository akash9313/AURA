"""
generate_project_readme Capability Events.
Published to EventBus during README generation workflow execution lifecycle.
"""

from enum import Enum


class GenerateReadmeEvent(Enum):
    """Event definitions for generate_project_readme capability."""
    CAPABILITY_STARTED = "capability_started"
    PROJECT_ANALYSIS_STARTED = "project_analysis_started"
    PROJECT_ANALYZED = "project_analyzed"
    TECHNOLOGY_DETECTED = "technology_detected"
    README_ANALYSIS_STARTED = "readme_analysis_started"
    README_PLAN_CREATED = "readme_plan_created"
    README_GENERATION_STARTED = "readme_generation_started"
    README_PREVIEW_READY = "readme_preview_ready"
    README_WRITTEN = "readme_written"
    README_VERIFICATION_STARTED = "readme_verification_started"
    README_VERIFIED = "readme_verified"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

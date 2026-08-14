"""
autonomous_development_mission Capability Events.
Published to EventBus during planning, requirement analysis, snapshotting, implementation, dependency tasks, testing, repair, code review, health checking, verification, and completion lifecycle.
"""

from enum import Enum


class MissionEvent(Enum):
    """Event definitions for autonomous_development_mission capability."""
    MISSION_STARTED = "mission_started"
    PROJECT_RESOLVED = "project_resolved"
    REQUIREMENTS_ANALYZED = "requirements_analyzed"
    PLAN_CREATED = "plan_created"
    SNAPSHOT_CREATED = "snapshot_created"
    IMPLEMENTATION_STARTED = "implementation_started"
    IMPLEMENTATION_COMPLETED = "implementation_completed"
    DEPENDENCY_TASK_STARTED = "dependency_task_started"
    DEPENDENCY_TASK_COMPLETED = "dependency_task_completed"
    TESTING_STARTED = "testing_started"
    TESTING_COMPLETED = "testing_completed"
    REPAIR_STARTED = "repair_started"
    REPAIR_COMPLETED = "repair_completed"
    REVIEW_STARTED = "review_started"
    REVIEW_COMPLETED = "review_completed"
    HEALTH_CHECK_STARTED = "health_check_started"
    HEALTH_CHECK_COMPLETED = "health_check_completed"
    VERIFICATION_STARTED = "verification_started"
    GOAL_VERIFIED = "goal_verified"
    MISSION_CHECKPOINT_CREATED = "mission_checkpoint_created"
    MISSION_WAITING_FOR_APPROVAL = "mission_waiting_for_approval"
    MISSION_CANCELLED = "mission_cancelled"
    MISSION_FAILED = "mission_failed"
    MISSION_COMPLETED = "mission_completed"

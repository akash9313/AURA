"""
git_branch_management Capability Events.
Published to EventBus during repository analysis, branch validation, creation, switching, deletion, conflict detection, verification, and completion lifecycle.
"""

from enum import Enum


class GitBranchEvent(Enum):
    """Event definitions for git_branch_management capability."""
    CAPABILITY_STARTED = "capability_started"
    REPOSITORY_RESOLVED = "repository_resolved"
    BRANCH_STATE_ANALYZED = "branch_state_analyzed"
    BRANCH_NAME_VALIDATED = "branch_name_validated"
    BRANCH_CREATE_STARTED = "branch_create_started"
    BRANCH_CREATED = "branch_created"
    BRANCH_SWITCH_STARTED = "branch_switch_started"
    BRANCH_SWITCHED = "branch_switched"
    BRANCH_DELETE_CONFIRMATION_REQUIRED = "branch_delete_confirmation_required"
    BRANCH_DELETED = "branch_deleted"
    BRANCH_OPERATION_BLOCKED = "branch_operation_blocked"
    BRANCH_VERIFICATION_STARTED = "branch_verification_started"
    BRANCH_VERIFIED = "branch_verified"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

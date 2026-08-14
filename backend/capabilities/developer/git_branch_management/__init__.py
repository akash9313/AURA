"""
AURA `git_branch_management` Capability Subsystem (`backend/capabilities/developer/git_branch_management/`).
Provides safe local Git branch creation, listing, switching, deletion, and status inspection with strict dirty worktree protection and protected branch guards.
"""

from capabilities.developer.git_branch_management.branch_manager import BranchManager
from capabilities.developer.git_branch_management.capability import GitBranchManagementCapability
from capabilities.developer.git_branch_management.configuration import GitBranchConfig
from capabilities.developer.git_branch_management.conflict_detector import BranchConflictDetector
from capabilities.developer.git_branch_management.events import GitBranchEvent
from capabilities.developer.git_branch_management.models import BranchInfo, BranchInputParams, BranchManagementResult
from capabilities.developer.git_branch_management.repository import GitRepositoryHandler
from capabilities.developer.git_branch_management.service import GitBranchManagementService
from capabilities.developer.git_branch_management.status_checker import BranchStatusChecker
from capabilities.developer.git_branch_management.verifier import BranchVerifier

__all__ = [
    "GitBranchManagementCapability",
    "GitBranchManagementService",
    "BranchManager",
    "GitRepositoryHandler",
    "BranchStatusChecker",
    "BranchConflictDetector",
    "BranchVerifier",
    "GitBranchConfig",
    "BranchInfo",
    "BranchInputParams",
    "BranchManagementResult",
    "GitBranchEvent",
]

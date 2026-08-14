"""
git_branch_management Capability Domain Models.
Defines BranchInfo, BranchInputParams, and BranchManagementResult.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class BranchInfo:
    """Information detailing a local or remote Git branch."""
    name: str
    head_commit: str = ""
    is_current: bool = False
    is_protected: bool = False
    upstream: Optional[str] = None
    ahead: int = 0
    behind: int = 0
    has_unmerged_commits: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "head_commit": self.head_commit,
            "is_current": self.is_current,
            "is_protected": self.is_protected,
            "upstream": self.upstream,
            "ahead": self.ahead,
            "behind": self.behind,
            "has_unmerged_commits": self.has_unmerged_commits,
        }


@dataclass
class BranchInputParams:
    """Input parameters for git_branch_management capability."""
    repository_path: Optional[str] = None
    operation: str = "GET_CURRENT_BRANCH"  # "CREATE_BRANCH", "LIST_BRANCHES", "GET_CURRENT_BRANCH", "SWITCH_BRANCH", "DELETE_LOCAL_BRANCH", "CHECK_BRANCH_STATUS"
    branch_name: Optional[str] = None
    base_branch: Optional[str] = None
    force: bool = False
    confirm: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BranchInputParams":
        op = data.get("operation") or data.get("action") or "GET_CURRENT_BRANCH"
        return cls(
            repository_path=data.get("repository_path") or data.get("project_path") or data.get("path") or data.get("directory"),
            operation=str(op).upper(),
            branch_name=data.get("branch_name") or data.get("name") or data.get("target_branch"),
            base_branch=data.get("base_branch") or data.get("from_branch") or data.get("start_point"),
            force=bool(data.get("force", False)),
            confirm=bool(data.get("confirm", False)),
        )


@dataclass
class BranchManagementResult:
    """Structured execution result returned by git_branch_management capability."""
    repository_path: str = ""
    operation: str = "GET_CURRENT_BRANCH"
    previous_branch: str = ""
    current_branch: str = ""
    target_branch: str = ""
    base_branch: str = ""
    head_commit: str = ""
    upstream: Optional[str] = None
    ahead: int = 0
    behind: int = 0
    working_tree_clean: bool = True
    protected_branch: bool = False
    conflicts: List[str] = field(default_factory=list)
    branches: List[Dict[str, Any]] = field(default_factory=list)
    verification_status: str = "VERIFIED"  # "VERIFIED", "FAILED", "BLOCKED"
    execution_duration: float = 0.0
    status: str = "completed"  # "completed", "failed", "blocked"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "repository_path": self.repository_path,
            "operation": self.operation,
            "previous_branch": self.previous_branch,
            "current_branch": self.current_branch,
            "target_branch": self.target_branch,
            "base_branch": self.base_branch,
            "head_commit": self.head_commit,
            "upstream": self.upstream,
            "ahead": self.ahead,
            "behind": self.behind,
            "working_tree_clean": self.working_tree_clean,
            "protected_branch": self.protected_branch,
            "conflicts": self.conflicts,
            "branches": self.branches,
            "verification_status": self.verification_status,
            "execution_duration": round(self.execution_duration, 3),
            "status": self.status,
            "error": self.error,
        }

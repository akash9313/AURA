"""
project_registry Domain Models.
Defines ProjectStatus, EnvironmentType, SupportedOperation, ProjectModel, EnvironmentModel,
ProjectRegistryInputParams, and ProjectRegistryResult.
"""

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class ProjectStatus(Enum):
    """Status states for registered projects."""
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    MISSING = "MISSING"
    INACCESSIBLE = "INACCESSIBLE"
    INVALID = "INVALID"
    UNREGISTERED = "UNREGISTERED"
    ARCHIVED = "ARCHIVED"
    UNKNOWN = "UNKNOWN"


class EnvironmentType(Enum):
    """Environment classifications."""
    DEVELOPMENT = "development"
    TESTING = "testing"
    STAGING = "staging"
    PREVIEW = "preview"
    PRODUCTION = "production"
    CUSTOM = "custom"


class SupportedOperation(Enum):
    """Supported operations for project_registry capability."""
    REGISTER_PROJECT = "REGISTER_PROJECT"
    UNREGISTER_PROJECT = "UNREGISTER_PROJECT"
    LIST_PROJECTS = "LIST_PROJECTS"
    GET_PROJECT = "GET_PROJECT"
    UPDATE_PROJECT = "UPDATE_PROJECT"
    SET_DEFAULT_PROJECT = "SET_DEFAULT_PROJECT"
    GET_DEFAULT_PROJECT = "GET_DEFAULT_PROJECT"
    REGISTER_ENVIRONMENT = "REGISTER_ENVIRONMENT"
    UPDATE_ENVIRONMENT = "UPDATE_ENVIRONMENT"
    REMOVE_ENVIRONMENT = "REMOVE_ENVIRONMENT"
    LIST_ENVIRONMENTS = "LIST_ENVIRONMENTS"
    RESOLVE_PROJECT = "RESOLVE_PROJECT"


@dataclass
class EnvironmentModel:
    """Model representing an environment registered for a project."""
    environment_id: str
    project_id: str
    name: str
    type: str = "production"  # development, testing, staging, preview, production, custom
    deployment_provider: Optional[str] = None
    deployment_id: Optional[str] = None
    deployment_url: Optional[str] = None
    health_endpoint: Optional[str] = None
    monitor_id: Optional[str] = None
    release_id: Optional[str] = None
    status: str = "UNKNOWN"  # HEALTHY, DEGRADED, UNHEALTHY, UNKNOWN
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "environment_id": self.environment_id,
            "project_id": self.project_id,
            "name": self.name,
            "type": self.type,
            "deployment_provider": self.deployment_provider,
            "deployment_id": self.deployment_id,
            "deployment_url": self.deployment_url,
            "health_endpoint": self.health_endpoint,
            "monitor_id": self.monitor_id,
            "release_id": self.release_id,
            "status": self.status,
            "created_at": round(self.created_at, 2),
            "updated_at": round(self.updated_at, 2),
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EnvironmentModel":
        return cls(
            environment_id=data.get("environment_id") or data.get("id", ""),
            project_id=data.get("project_id", ""),
            name=data.get("name") or "production",
            type=data.get("type") or "production",
            deployment_provider=data.get("deployment_provider") or data.get("provider"),
            deployment_id=data.get("deployment_id"),
            deployment_url=data.get("deployment_url") or data.get("url"),
            health_endpoint=data.get("health_endpoint") or data.get("endpoint"),
            monitor_id=data.get("monitor_id"),
            release_id=data.get("release_id"),
            status=data.get("status") or "UNKNOWN",
            created_at=data.get("created_at") or time.time(),
            updated_at=data.get("updated_at") or time.time(),
            metadata=data.get("metadata") or {},
        )


@dataclass
class ProjectModel:
    """Model representing a registered project in AURA."""
    project_id: str
    name: str
    display_name: str
    description: str
    local_path: str
    repository_path: Optional[str] = None
    git_remote_metadata: Dict[str, Any] = field(default_factory=dict)
    default_branch: str = "main"
    technology_stack: str = "unknown"
    framework: str = "unknown"
    package_manager: str = "unknown"
    entry_point: str = "unknown"
    registered_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    last_verified_at: float = field(default_factory=time.time)
    status: str = "ACTIVE"
    is_default: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)
    environments: List[EnvironmentModel] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "name": self.name,
            "display_name": self.display_name,
            "description": self.description,
            "local_path": self.local_path,
            "repository_path": self.repository_path,
            "git_remote_metadata": self.git_remote_metadata,
            "default_branch": self.default_branch,
            "technology_stack": self.technology_stack,
            "framework": self.framework,
            "package_manager": self.package_manager,
            "entry_point": self.entry_point,
            "registered_at": round(self.registered_at, 2),
            "updated_at": round(self.updated_at, 2),
            "last_verified_at": round(self.last_verified_at, 2),
            "status": self.status,
            "is_default": self.is_default,
            "metadata": self.metadata,
            "environments": [e.to_dict() for e in self.environments],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProjectModel":
        envs_raw = data.get("environments") or []
        envs = [EnvironmentModel.from_dict(e) if isinstance(e, dict) else e for e in envs_raw]

        return cls(
            project_id=data.get("project_id") or data.get("id", ""),
            name=data.get("name", "unknown"),
            display_name=data.get("display_name") or data.get("name", "unknown"),
            description=data.get("description", ""),
            local_path=data.get("local_path") or data.get("path", ""),
            repository_path=data.get("repository_path") or data.get("repo_path"),
            git_remote_metadata=data.get("git_remote_metadata") or {},
            default_branch=data.get("default_branch", "main"),
            technology_stack=data.get("technology_stack", "unknown"),
            framework=data.get("framework", "unknown"),
            package_manager=data.get("package_manager", "unknown"),
            entry_point=data.get("entry_point", "unknown"),
            registered_at=data.get("registered_at") or time.time(),
            updated_at=data.get("updated_at") or time.time(),
            last_verified_at=data.get("last_verified_at") or time.time(),
            status=data.get("status") or "ACTIVE",
            is_default=bool(data.get("is_default", False)),
            metadata=data.get("metadata") or {},
            environments=envs,
        )


@dataclass
class ProjectRegistryInputParams:
    """Input parameters for project_registry capability."""
    operation: str = "LIST_PROJECTS"
    project_id: Optional[str] = None
    project_name: Optional[str] = None
    project_path: Optional[str] = None
    description: Optional[str] = None
    environment_name: Optional[str] = None
    environment_type: Optional[str] = None
    environment_id: Optional[str] = None
    deployment_provider: Optional[str] = None
    deployment_url: Optional[str] = None
    health_endpoint: Optional[str] = None
    query: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    filters: Dict[str, Any] = field(default_factory=dict)
    is_default: bool = False
    authorized: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProjectRegistryInputParams":
        op = data.get("operation") or data.get("action") or "LIST_PROJECTS"
        query_str = data.get("query") or data.get("search") or data.get("name") or data.get("path")

        # Translate natural language intent
        if query_str and not data.get("operation"):
            q_lower = query_str.lower()
            if "register" in q_lower or "add" in q_lower:
                op = "REGISTER_PROJECT"
            elif "forget" in q_lower or "unregister" in q_lower or "remove" in q_lower:
                op = "UNREGISTER_PROJECT"
            elif "default" in q_lower:
                if "set" in q_lower or "use" in q_lower:
                    op = "SET_DEFAULT_PROJECT"
                else:
                    op = "GET_DEFAULT_PROJECT"
            elif "environment" in q_lower:
                op = "LIST_ENVIRONMENTS"

        return cls(
            operation=str(op).upper(),
            project_id=data.get("project_id") or data.get("id"),
            project_name=data.get("project_name") or data.get("name"),
            project_path=data.get("project_path") or data.get("path") or data.get("local_path") or data.get("directory"),
            description=data.get("description"),
            environment_name=data.get("environment_name") or data.get("environment"),
            environment_type=data.get("environment_type") or data.get("type"),
            environment_id=data.get("environment_id"),
            deployment_provider=data.get("deployment_provider") or data.get("provider"),
            deployment_url=data.get("deployment_url") or data.get("url"),
            health_endpoint=data.get("health_endpoint") or data.get("endpoint"),
            query=query_str,
            metadata=data.get("metadata") or {},
            filters=data.get("filters") or {},
            is_default=bool(data.get("is_default", False)),
            authorized=bool(data.get("authorized", False)),
        )


@dataclass
class ProjectRegistryResult:
    """Result model returned by project_registry capability."""
    project_id: Optional[str] = None
    project_name: Optional[str] = None
    project_path: Optional[str] = None
    repository_path: Optional[str] = None
    framework: Optional[str] = None
    technology_stack: Optional[str] = None
    default_branch: Optional[str] = None
    status: str = "ACTIVE"
    is_default: bool = False
    last_verified_at: float = field(default_factory=time.time)
    environments: List[Dict[str, Any]] = field(default_factory=list)
    projects_list: List[Dict[str, Any]] = field(default_factory=list)
    candidates: List[Dict[str, Any]] = field(default_factory=list)
    resolution_confidence: float = 1.0
    ambiguous: bool = False
    verification_status: str = "VERIFIED"
    execution_duration: float = 0.0
    execution_status: str = "completed"  # "completed", "failed"
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "project_name": self.project_name,
            "project_path": self.project_path,
            "repository_path": self.repository_path,
            "framework": self.framework,
            "technology_stack": self.technology_stack,
            "default_branch": self.default_branch,
            "status": self.status,
            "is_default": self.is_default,
            "last_verified_at": round(self.last_verified_at, 2),
            "environments": self.environments,
            "projects_list": self.projects_list,
            "candidates": self.candidates,
            "resolution_confidence": round(self.resolution_confidence, 2),
            "ambiguous": self.ambiguous,
            "verification_status": self.verification_status,
            "execution_duration": round(self.execution_duration, 3),
            "status": self.execution_status,
            "error": self.error,
        }

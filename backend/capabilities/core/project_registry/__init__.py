"""
project_registry Subsystem Package.
Provides persistent, structured project metadata registry for AURA AI Operating System.
"""

from core.project_registry.capability import ProjectRegistryCapability
from core.project_registry.configuration import ProjectRegistryConfig
from core.project_registry.environment_manager import EnvironmentManager
from core.project_registry.events import ProjectRegistryEvent
from core.project_registry.models import (
    EnvironmentModel,
    EnvironmentType,
    ProjectModel,
    ProjectRegistryInputParams,
    ProjectRegistryResult,
    ProjectStatus,
    SupportedOperation,
)
from core.project_registry.project_detector import ProjectDetector
from core.project_registry.project_resolver import ProjectResolver
from core.project_registry.repository import ProjectRepository
from core.project_registry.service import ProjectRegistryService
from core.project_registry.validation import PathValidator

__all__ = [
    "ProjectRegistryCapability",
    "ProjectRegistryService",
    "ProjectRegistryInputParams",
    "ProjectRegistryResult",
    "ProjectModel",
    "EnvironmentModel",
    "ProjectStatus",
    "EnvironmentType",
    "SupportedOperation",
    "ProjectRegistryConfig",
    "ProjectRegistryEvent",
    "ProjectDetector",
    "PathValidator",
    "EnvironmentManager",
    "ProjectResolver",
    "ProjectRepository",
]

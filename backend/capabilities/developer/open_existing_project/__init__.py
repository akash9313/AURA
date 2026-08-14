"""
AURA `open_existing_project` Capability Subsystem (`backend/capabilities/developer/open_existing_project/`).
Scans, detects, and opens existing software projects in host code editors.
"""

from capabilities.developer.open_existing_project.capability import OpenExistingProjectCapability
from capabilities.developer.open_existing_project.configuration import OpenProjectConfig
from capabilities.developer.open_existing_project.editor_launcher import (
    EditorLauncher,
    EditorLaunchError,
    EditorNotInstalledError,
)
from capabilities.developer.open_existing_project.events import OpenProjectEvent
from capabilities.developer.open_existing_project.locator import ProjectLocator, ProjectNotFoundError
from capabilities.developer.open_existing_project.models import (
    OpenProjectInputParams,
    OpenProjectResult,
    ProjectCandidate,
    ProjectMetadata,
)
from capabilities.developer.open_existing_project.project_detector import ProjectDetector
from capabilities.developer.open_existing_project.service import OpenExistingProjectService
from capabilities.developer.open_existing_project.verifier import ProjectVerifier, VerificationError

__all__ = [
    "OpenExistingProjectCapability",
    "OpenExistingProjectService",
    "ProjectLocator",
    "ProjectDetector",
    "EditorLauncher",
    "ProjectVerifier",
    "OpenProjectConfig",
    "OpenProjectInputParams",
    "ProjectMetadata",
    "ProjectCandidate",
    "OpenProjectResult",
    "OpenProjectEvent",
    "ProjectNotFoundError",
    "EditorNotInstalledError",
    "EditorLaunchError",
    "VerificationError",
]

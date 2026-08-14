"""
AURA `generate_project_readme` Capability Subsystem (`backend/capabilities/developer/generate_project_readme/`).
Inspects project manifests, detects technologies cleanly without hallucination, constructs evidence-based README Markdown,
supports create/update/regenerate/preview modes, enforces secret safety, and empirically verifies file integrity.
"""

from capabilities.developer.generate_project_readme.capability import GenerateProjectReadmeCapability
from capabilities.developer.generate_project_readme.configuration import GenerateReadmeConfig
from capabilities.developer.generate_project_readme.events import GenerateReadmeEvent
from capabilities.developer.generate_project_readme.file_writer import FileWriter, PathTraversalError, SecretInDocumentationError
from capabilities.developer.generate_project_readme.models import GenerateReadmeInputParams, GenerateReadmeResult
from capabilities.developer.generate_project_readme.readme_generator import ReadmeGenerator
from capabilities.developer.generate_project_readme.service import GenerateReadmeService
from capabilities.developer.generate_project_readme.structure_analyzer import StructureAnalyzer
from capabilities.developer.generate_project_readme.technology_detector import TechnologyDetector
from capabilities.developer.generate_project_readme.verifier import ReadmeVerifier

__all__ = [
    "GenerateProjectReadmeCapability",
    "GenerateReadmeService",
    "TechnologyDetector",
    "StructureAnalyzer",
    "ReadmeGenerator",
    "FileWriter",
    "ReadmeVerifier",
    "GenerateReadmeConfig",
    "GenerateReadmeInputParams",
    "GenerateReadmeResult",
    "GenerateReadmeEvent",
    "PathTraversalError",
    "SecretInDocumentationError",
]

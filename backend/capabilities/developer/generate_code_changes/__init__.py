"""
AURA `generate_code_changes` Capability Subsystem (`backend/capabilities/developer/generate_code_changes/`).
Analyzes project architecture, generates structured change plans, applies safe patches with backup checkpoints,
enforces path traversal and protected file rules, runs syntax validation, triggers atomic rollback on failure,
and empirically verifies code changes.
"""

from capabilities.developer.generate_code_changes.architecture_analyzer import ArchitectureAnalyzer
from capabilities.developer.generate_code_changes.capability import GenerateCodeChangesCapability
from capabilities.developer.generate_code_changes.change_planner import ChangePlanner
from capabilities.developer.generate_code_changes.code_generator import CodeGenerator
from capabilities.developer.generate_code_changes.configuration import GenerateCodeConfig
from capabilities.developer.generate_code_changes.events import GenerateCodeEvent
from capabilities.developer.generate_code_changes.file_selector import FileSelector
from capabilities.developer.generate_code_changes.models import ChangePlan, GenerateCodeInputParams, GenerateCodeResult
from capabilities.developer.generate_code_changes.patch_manager import PatchManager, PathTraversalError, ProtectedFileError
from capabilities.developer.generate_code_changes.service import GenerateCodeChangesService
from capabilities.developer.generate_code_changes.validation_runner import ValidationRunner
from capabilities.developer.generate_code_changes.verifier import CodeChangeVerifier

__all__ = [
    "GenerateCodeChangesCapability",
    "GenerateCodeChangesService",
    "ArchitectureAnalyzer",
    "FileSelector",
    "ChangePlanner",
    "CodeGenerator",
    "PatchManager",
    "ValidationRunner",
    "CodeChangeVerifier",
    "GenerateCodeConfig",
    "GenerateCodeInputParams",
    "GenerateCodeResult",
    "ChangePlan",
    "GenerateCodeEvent",
    "PathTraversalError",
    "ProtectedFileError",
]

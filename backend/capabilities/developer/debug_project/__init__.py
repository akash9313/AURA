"""
AURA `debug_project` Capability Subsystem (`backend/capabilities/developer/debug_project/`).
Diagnoses and fixes development and runtime errors across software projects using structured OBSERVE -> DIAGNOSE -> PLAN -> PROPOSE/EXECUTE -> TEST -> VERIFY -> REPORT pipeline.
"""

from capabilities.developer.debug_project.capability import DebugProjectCapability
from capabilities.developer.debug_project.configuration import DebugProjectConfig
from capabilities.developer.debug_project.error_parser import ErrorParser
from capabilities.developer.debug_project.events import DebugProjectEvent
from capabilities.developer.debug_project.fix_planner import FixPlanner, OutOfBoundsPathError
from capabilities.developer.debug_project.models import (
    DebugInputParams,
    DebugProjectResult,
    DiagnosticReport,
    FixPlan,
    PatchRecord,
)
from capabilities.developer.debug_project.patch_manager import PatchExecutionError, PatchManager
from capabilities.developer.debug_project.project_analyzer import ProjectAnalyzer
from capabilities.developer.debug_project.service import DebugProjectService
from capabilities.developer.debug_project.test_runner import TestRunner
from capabilities.developer.debug_project.verifier import DebugVerifier

__all__ = [
    "DebugProjectCapability",
    "DebugProjectService",
    "ProjectAnalyzer",
    "ErrorParser",
    "FixPlanner",
    "PatchManager",
    "TestRunner",
    "DebugVerifier",
    "DebugProjectConfig",
    "DebugInputParams",
    "DiagnosticReport",
    "FixPlan",
    "PatchRecord",
    "DebugProjectResult",
    "DebugProjectEvent",
    "OutOfBoundsPathError",
    "PatchExecutionError",
]

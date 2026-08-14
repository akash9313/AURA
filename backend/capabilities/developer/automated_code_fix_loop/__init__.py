"""
AURA `automated_code_fix_loop` Capability Subsystem (`backend/capabilities/developer/automated_code_fix_loop/`).
Orchestrates a bounded autonomous development loop that diagnoses and repairs project failures by integrating
health checking, testing, debugging, snapshot checkpointing, code generation, code review, regression checking, and safe rollbacks.
"""

from capabilities.developer.automated_code_fix_loop.attempt_runner import AttemptRunner
from capabilities.developer.automated_code_fix_loop.capability import AutomatedCodeFixLoopCapability
from capabilities.developer.automated_code_fix_loop.configuration import FixLoopConfig
from capabilities.developer.automated_code_fix_loop.diagnosis_collector import DiagnosisCollector
from capabilities.developer.automated_code_fix_loop.events import FixLoopEvent
from capabilities.developer.automated_code_fix_loop.models import AttemptRecord, FixLoopInputParams, FixLoopResult
from capabilities.developer.automated_code_fix_loop.patch_policy import PatchPolicy
from capabilities.developer.automated_code_fix_loop.rollback_manager import RollbackManager
from capabilities.developer.automated_code_fix_loop.service import AutomatedCodeFixLoopService
from capabilities.developer.automated_code_fix_loop.verifier import FixLoopVerifier

__all__ = [
    "AutomatedCodeFixLoopCapability",
    "AutomatedCodeFixLoopService",
    "DiagnosisCollector",
    "PatchPolicy",
    "AttemptRunner",
    "RollbackManager",
    "FixLoopVerifier",
    "FixLoopConfig",
    "FixLoopInputParams",
    "AttemptRecord",
    "FixLoopResult",
    "FixLoopEvent",
]

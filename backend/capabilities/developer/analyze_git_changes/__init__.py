"""
AURA `analyze_git_changes` Capability Subsystem (`backend/capabilities/developer/analyze_git_changes/`).
Provides structured, read-only analysis of Git working tree, staged, unstaged, and commit diffs with file classification, secret scanning, domain impact detection, and risk assessment.
"""

from capabilities.developer.analyze_git_changes.capability import AnalyzeGitChangesCapability
from capabilities.developer.analyze_git_changes.change_analyzer import ChangeAnalyzer
from capabilities.developer.analyze_git_changes.configuration import GitAnalysisConfig
from capabilities.developer.analyze_git_changes.diff_parser import DiffParser
from capabilities.developer.analyze_git_changes.events import GitAnalysisEvent
from capabilities.developer.analyze_git_changes.file_classifier import FileClassifier
from capabilities.developer.analyze_git_changes.models import GitAnalysisInputParams, GitAnalysisResult
from capabilities.developer.analyze_git_changes.repository import GitAnalysisRepository
from capabilities.developer.analyze_git_changes.secret_detector import SecretDetector
from capabilities.developer.analyze_git_changes.service import AnalyzeGitChangesService
from capabilities.developer.analyze_git_changes.summary_generator import SummaryGenerator
from capabilities.developer.analyze_git_changes.verifier import AnalysisVerifier

__all__ = [
    "AnalyzeGitChangesCapability",
    "AnalyzeGitChangesService",
    "GitAnalysisRepository",
    "DiffParser",
    "FileClassifier",
    "SecretDetector",
    "ChangeAnalyzer",
    "SummaryGenerator",
    "AnalysisVerifier",
    "GitAnalysisConfig",
    "GitAnalysisInputParams",
    "GitAnalysisResult",
    "GitAnalysisEvent",
]

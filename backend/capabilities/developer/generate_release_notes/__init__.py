"""
AURA `generate_release_notes` Capability Subsystem (`backend/capabilities/developer/generate_release_notes/`).
Provides evidence-based generation of release notes and changelogs from Git commits and file diffs with category classification, breaking change detection, secret redaction, and verification.
"""

from capabilities.developer.generate_release_notes.capability import GenerateReleaseNotesCapability
from capabilities.developer.generate_release_notes.change_classifier import ChangeClassifier
from capabilities.developer.generate_release_notes.configuration import ReleaseNotesConfig
from capabilities.developer.generate_release_notes.events import ReleaseNotesEvent
from capabilities.developer.generate_release_notes.git_history import GitHistoryFetcher
from capabilities.developer.generate_release_notes.models import ReleaseNotesInputParams, ReleaseNotesResult
from capabilities.developer.generate_release_notes.notes_generator import NotesGenerator
from capabilities.developer.generate_release_notes.service import GenerateReleaseNotesService
from capabilities.developer.generate_release_notes.verifier import ReleaseNotesVerifier

__all__ = [
    "GenerateReleaseNotesCapability",
    "GenerateReleaseNotesService",
    "GitHistoryFetcher",
    "ChangeClassifier",
    "NotesGenerator",
    "ReleaseNotesVerifier",
    "ReleaseNotesConfig",
    "ReleaseNotesInputParams",
    "ReleaseNotesResult",
    "ReleaseNotesEvent",
]

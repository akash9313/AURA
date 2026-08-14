"""
AURA `run_project_tests` Capability Subsystem (`backend/capabilities/developer/run_project_tests/`).
Discovers project test configurations (unittest, pytest, jest, vitest, mocha, flutter, maven, gradle, ctest),
resolves safe command arguments, executes test processes asynchronously with timeout guards, parses output streams,
analyzes test failures, evaluates verification status, and records operational experience in Mission Memory.
"""

from capabilities.developer.run_project_tests.capability import RunProjectTestsCapability
from capabilities.developer.run_project_tests.command_resolver import CommandResolver
from capabilities.developer.run_project_tests.configuration import RunTestsConfig
from capabilities.developer.run_project_tests.coverage import CoverageCollector
from capabilities.developer.run_project_tests.events import RunTestsEvent
from capabilities.developer.run_project_tests.models import RunTestsInputParams, RunTestsResult, TestFailureDetail
from capabilities.developer.run_project_tests.output_parser import TestOutputParser
from capabilities.developer.run_project_tests.process_manager import TestProcessManager
from capabilities.developer.run_project_tests.result_analyzer import ResultAnalyzer
from capabilities.developer.run_project_tests.service import RunProjectTestsService
from capabilities.developer.run_project_tests.test_discovery import TestDiscovery
from capabilities.developer.run_project_tests.verifier import TestVerifier

__all__ = [
    "RunProjectTestsCapability",
    "RunProjectTestsService",
    "TestDiscovery",
    "CommandResolver",
    "TestProcessManager",
    "TestOutputParser",
    "ResultAnalyzer",
    "CoverageCollector",
    "TestVerifier",
    "RunTestsConfig",
    "RunTestsInputParams",
    "RunTestsResult",
    "TestFailureDetail",
    "RunTestsEvent",
]

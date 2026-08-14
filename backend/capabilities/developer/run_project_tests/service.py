"""
run_project_tests Service Implementation.
Orchestrates read-only test discovery, command resolution, process execution, output parsing,
result analysis, verification, and Mission Memory recording.
Strictly READ-ONLY with respect to repository source code!
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, Optional

from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams
from capabilities.developer.run_project_tests.command_resolver import CommandResolver
from capabilities.developer.run_project_tests.configuration import RunTestsConfig
from capabilities.developer.run_project_tests.coverage import CoverageCollector
from capabilities.developer.run_project_tests.events import RunTestsEvent
from capabilities.developer.run_project_tests.models import RunTestsInputParams, RunTestsResult
from capabilities.developer.run_project_tests.output_parser import TestOutputParser
from capabilities.developer.run_project_tests.process_manager import TestProcessManager
from capabilities.developer.run_project_tests.result_analyzer import ResultAnalyzer
from capabilities.developer.run_project_tests.test_discovery import TestDiscovery
from capabilities.developer.run_project_tests.verifier import TestVerifier

logger = logging.getLogger("AURA.Capabilities.RunTests.Service")


class RunProjectTestsService:
    """
    Service executing run_project_tests capability workflow.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[RunTestsConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or RunTestsConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.discovery = TestDiscovery()
        self.resolver = CommandResolver()
        self.process_manager = TestProcessManager()
        self.parser = TestOutputParser()
        self.analyzer = ResultAnalyzer()
        self.coverage_collector = CoverageCollector()
        self.verifier = TestVerifier()

    async def execute_run_tests(self, inputs: Dict[str, Any]) -> RunTestsResult:
        """
        Execute read-only run_project_tests workflow.

        Args:
            inputs: Parameter dictionary.

        Returns:
            RunTestsResult object.
        """
        start_time = time.time()
        params = RunTestsInputParams.from_dict(inputs)
        logger.info(f"Starting run_project_tests for inputs: {inputs}...")
        self._publish_event(RunTestsEvent.CAPABILITY_STARTED, {"inputs": inputs})

        # 1. Resolve Project Directory
        if params.project_path and os.path.exists(params.project_path):
            root_path = os.path.abspath(params.project_path)
            meta, candidates = None, []
        else:
            open_params = OpenProjectInputParams(project_name=params.project_path, absolute_path=params.project_path)
            meta, candidates = self.locator.locate_project(open_params)
            root_path = meta.root_path if meta else os.getcwd()
            root_path = os.path.abspath(root_path)

        if not os.path.isdir(root_path):
            err_msg = f"Project path '{root_path}' does not exist!"
            logger.error(err_msg)
            self._publish_event(RunTestsEvent.CAPABILITY_FAILED, {"error": err_msg})
            return RunTestsResult(
                project_path=root_path,
                test_scope=params.test_scope,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        proj_name = os.path.basename(root_path)

        # 2. Discover Test Setup & Framework
        self._publish_event(RunTestsEvent.TEST_DISCOVERY_STARTED, {"path": root_path})
        setup = self.discovery.discover_test_setup(root_path)
        self._publish_event(RunTestsEvent.TEST_FRAMEWORK_DETECTED, {
            "framework": setup["framework"],
            "test_framework": setup["test_framework"],
        })

        # 3. Resolve Execution Command & Scope
        cmd_args = self.resolver.resolve_test_command(
            root_path=root_path,
            test_setup=setup,
            test_scope=params.test_scope,
            specific_files=params.specific_files,
            changed_files=params.changed_files,
        )
        command_str = " ".join(cmd_args)
        self._publish_event(RunTestsEvent.TEST_SCOPE_SELECTED, {"scope": params.test_scope, "command": command_str})

        # 4. Execute Test Process Asynchronously
        self._publish_event(RunTestsEvent.TEST_STARTED, {"command": command_str})
        exit_code, stdout, stderr, proc_duration, proc_status = await self.process_manager.execute_test_command(
            root_path=root_path,
            cmd_args=cmd_args,
            timeout_seconds=params.timeout_seconds,
        )

        if proc_status == "TIMED_OUT":
            err_msg = f"Test command '{command_str}' timed out after {params.timeout_seconds}s."
            self._publish_event(RunTestsEvent.CAPABILITY_FAILED, {"error": err_msg})
            return RunTestsResult(
                project_name=proj_name,
                project_path=root_path,
                framework=setup["framework"],
                test_framework=setup["test_framework"],
                test_scope=params.test_scope,
                command=command_str,
                duration=proc_duration,
                verification_status="failed",
                status="timed_out",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        # 5. Parse Output & Failure Details
        counts, failures = self.parser.parse_output(stdout, stderr, exit_code)
        if failures:
            for f in failures:
                self._publish_event(RunTestsEvent.TEST_FAILED, f.to_dict())

        # 6. Analyze Results & Coverage
        analysis = self.analyzer.analyze_results(counts, failures)
        coverage_data = self.coverage_collector.collect_coverage(root_path) if self.config.parse_coverage_if_available else None
        self._publish_event(RunTestsEvent.TEST_ANALYSIS_COMPLETED, analysis)

        # 7. Verify Test Run Outcome
        is_verified, v_status, evidence = await self.verifier.verify_test_run(
            root_path=root_path,
            test_scope=params.test_scope,
            exit_code=exit_code,
            tests_passed=counts["passed"],
            tests_failed=counts["failed"],
        )

        total_duration = time.time() - start_time

        result = RunTestsResult(
            project_name=proj_name,
            project_path=root_path,
            framework=setup["framework"],
            test_framework=setup["test_framework"],
            test_scope=params.test_scope,
            command=command_str,
            tests_discovered=counts["discovered"],
            tests_run=counts["run"],
            tests_passed=counts["passed"],
            tests_failed=counts["failed"],
            tests_skipped=counts["skipped"],
            failures=[f.to_dict() for f in failures],
            coverage=coverage_data,
            duration=proc_duration,
            verification_status=v_status,
            execution_duration=total_duration,
            status="completed" if (exit_code == 0 and counts["failed"] == 0) else "failed",
        )

        # 8. Record Operational Memory
        if is_verified and self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Run tests for {proj_name}",
                    goal=root_path,
                    status=result.status,
                    capability_usage=["run_project_tests"],
                    verification_evidence=evidence,
                )
            except Exception as e:
                logger.warning(f"Failed to record run_project_tests experience in Mission Memory: {e}")

        self._publish_event(RunTestsEvent.TEST_COMPLETED, result.to_dict())
        self._publish_event(RunTestsEvent.CAPABILITY_COMPLETED, result.to_dict())
        logger.info(f"Successfully finished run_project_tests for '{proj_name}': status={result.status}, v_status={v_status} in {total_duration:.3f}s!")
        return result

    def _publish_event(self, event: RunTestsEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish run_project_tests event '{event.value}': {e}")

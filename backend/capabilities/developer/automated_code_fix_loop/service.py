"""
automated_code_fix_loop Service Implementation.
Orchestrates bounded autonomous code repair loop by integrating existing capabilities:
project_health_check -> run_project_tests -> debug_project -> project_snapshot_restore -> generate_code_changes -> review_code_changes -> run_project_tests.
Strictly bounded: NO INFINITE LOOPS!
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, List, Optional

from capabilities.developer.automated_code_fix_loop.attempt_runner import AttemptRunner
from capabilities.developer.automated_code_fix_loop.configuration import FixLoopConfig
from capabilities.developer.automated_code_fix_loop.events import FixLoopEvent
from capabilities.developer.automated_code_fix_loop.models import AttemptRecord, FixLoopInputParams, FixLoopResult
from capabilities.developer.automated_code_fix_loop.verifier import FixLoopVerifier
from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams
from capabilities.developer.project_snapshot_restore.service import ProjectSnapshotRestoreService
from capabilities.developer.run_project_tests.service import RunProjectTestsService

logger = logging.getLogger("AURA.Capabilities.FixLoop.Service")


class AutomatedCodeFixLoopService:
    """
    Service executing automated_code_fix_loop capability workflow.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[FixLoopConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or FixLoopConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.test_service = RunProjectTestsService(memory_service=memory_service)
        self.snapshot_service = ProjectSnapshotRestoreService(memory_service=memory_service)
        self.attempt_runner = AttemptRunner(config=self.config, memory_service=memory_service)
        self.verifier = FixLoopVerifier()

    async def execute_fix_loop(self, inputs: Dict[str, Any]) -> FixLoopResult:
        """
        Execute automated_code_fix_loop workflow.

        Args:
            inputs: Parameter dictionary.

        Returns:
            FixLoopResult object.
        """
        start_time = time.time()
        params = FixLoopInputParams.from_dict(inputs)
        logger.info(f"Starting automated_code_fix_loop for inputs: {inputs}...")
        self._publish_event(FixLoopEvent.CAPABILITY_STARTED, {"inputs": inputs})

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
            self._publish_event(FixLoopEvent.CAPABILITY_FAILED, {"error": err_msg})
            return FixLoopResult(
                project_path=root_path,
                final_status="FAILED",
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        proj_name = os.path.basename(root_path)

        # 2. Establish Baseline Test Result
        self._publish_event(FixLoopEvent.BASELINE_ANALYSIS_STARTED, {"path": root_path})
        baseline_test = await self.test_service.execute_run_tests({
            "project_path": root_path,
            "test_scope": "all",
        })
        baseline_dict = baseline_test.to_dict()
        self._publish_event(FixLoopEvent.BASELINE_ESTABLISHED, baseline_dict)

        initial_failures = baseline_test.tests_failed

        # Check ALREADY_HEALTHY condition
        if baseline_test.status == "completed" and initial_failures == 0:
            logger.info(f"Project '{proj_name}' is ALREADY_HEALTHY (0 test failures). No changes required.")
            result = FixLoopResult(
                project_name=proj_name,
                project_path=root_path,
                initial_status="HEALTHY",
                final_status="ALREADY_HEALTHY",
                initial_failures=0,
                final_failures=0,
                tests_before=baseline_dict,
                tests_after=baseline_dict,
                execution_duration=time.time() - start_time,
                status="completed",
            )
            self._publish_event(FixLoopEvent.CAPABILITY_COMPLETED, result.to_dict())
            return result

        # 3. Create Baseline Recovery Snapshot
        baseline_snap = await self.snapshot_service.execute_snapshot_action({
            "action": "create",
            "project_path": root_path,
        })
        baseline_snap_id = baseline_snap.snapshot_id

        attempt_records: List[AttemptRecord] = []
        snapshots_created: List[str] = [baseline_snap_id]
        rollbacks_count = 0
        successful_attempt: Optional[Dict[str, Any]] = None

        final_status = "MAX_ATTEMPTS_REACHED"
        current_test_result = baseline_dict

        # 4. Core Bounded Repair Loop
        for att_num in range(1, params.max_attempts + 1):
            if time.time() - start_time > params.max_execution_time:
                logger.warning(f"Fix loop exceeded max execution time ({params.max_execution_time}s). Timing out...")
                final_status = "TIMEOUT"
                break

            self._publish_event(FixLoopEvent.REPAIR_ATTEMPT_STARTED, {"attempt": att_num})
            attempt_rec = await self.attempt_runner.execute_attempt(
                root_path=root_path,
                attempt_number=att_num,
                baseline_test_result=current_test_result,
                params=params,
            )
            attempt_records.append(attempt_rec)

            if attempt_rec.snapshot_id:
                snapshots_created.append(attempt_rec.snapshot_id)
            if attempt_rec.rollback_result:
                rollbacks_count += 1

            if attempt_rec.status == "SUCCEEDED":
                self._publish_event(FixLoopEvent.REPAIR_SUCCEEDED, attempt_rec.to_dict())
                successful_attempt = attempt_rec.to_dict()
                current_test_result = attempt_rec.tests_after
                final_status = "SUCCESS"
                break
            elif attempt_rec.status == "MANUAL_REVIEW_REQUIRED":
                self._publish_event(FixLoopEvent.MANUAL_REVIEW_REQUIRED, attempt_rec.to_dict())
                final_status = "MANUAL_REVIEW_REQUIRED"
                break
            else:
                self._publish_event(FixLoopEvent.REPAIR_ATTEMPT_FAILED, attempt_rec.to_dict())

        # If loop finished without success, ensure project is rolled back to baseline snapshot
        if final_status not in ("SUCCESS", "ALREADY_HEALTHY"):
            logger.warning(f"Fix loop did not succeed (final_status='{final_status}'). Reverting to baseline snapshot '{baseline_snap_id}'...")
            await self.snapshot_service.execute_snapshot_action({
                "action": "restore",
                "project_path": root_path,
                "snapshot_id": baseline_snap_id,
                "restore_mode": "force_restore",
                "force": True,
            })
            rollbacks_count += 1

        final_test = await self.test_service.execute_run_tests({
            "project_path": root_path,
            "test_scope": "all",
        })
        final_test_dict = final_test.to_dict()

        # 5. Verify Loop Outcome
        is_verified, evidence = await self.verifier.verify_loop_outcome(
            root_path=root_path,
            initial_failures=initial_failures,
            final_failures=final_test.tests_failed,
            final_status=final_status,
        )

        total_duration = time.time() - start_time

        result = FixLoopResult(
            project_name=proj_name,
            project_path=root_path,
            initial_status="UNHEALTHY" if initial_failures > 0 else "HEALTHY",
            final_status=final_status,
            attempts=[a.to_dict() for a in attempt_records],
            successful_attempt=successful_attempt,
            modified_files=successful_attempt.get("affected_files", []) if successful_attempt else [],
            total_changes=len(attempt_records),
            initial_failures=initial_failures,
            final_failures=final_test.tests_failed,
            tests_before=baseline_dict,
            tests_after=final_test_dict,
            review_summary=successful_attempt.get("review_result", {}) if successful_attempt else {},
            snapshots_created=snapshots_created,
            rollbacks_performed=rollbacks_count,
            execution_duration=total_duration,
            status="completed" if is_verified else "failed",
        )

        # 6. Record Operational Memory
        if self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Automated code fix loop for {proj_name}",
                    goal=root_path,
                    status=result.status,
                    capability_usage=["automated_code_fix_loop"],
                    verification_evidence=evidence,
                )
            except Exception as e:
                logger.warning(f"Failed to record automated_code_fix_loop in Mission Memory: {e}")

        self._publish_event(FixLoopEvent.CAPABILITY_COMPLETED, result.to_dict())
        logger.info(f"Successfully finished automated_code_fix_loop for '{proj_name}': final_status='{final_status}' in {total_duration:.3f}s!")
        return result

    def _publish_event(self, event: FixLoopEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish automated_code_fix_loop event '{event.value}': {e}")

"""
autonomous_development_mission Service Implementation.
Master Developer Mission Orchestrator coordinating open_existing_project, project_health_check,
project_snapshot_restore, generate_code_changes, install_project_dependency, run_project_tests,
automated_code_fix_loop, review_code_changes, GoalVerificationService, and MissionMemory.
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, List, Optional

from capabilities.developer.automated_code_fix_loop.service import AutomatedCodeFixLoopService
from capabilities.developer.autonomous_development_mission.checkpoint_manager import CheckpointManager
from capabilities.developer.autonomous_development_mission.configuration import MissionConfig
from capabilities.developer.autonomous_development_mission.events import MissionEvent
from capabilities.developer.autonomous_development_mission.mission_planner import MissionPlanner
from capabilities.developer.autonomous_development_mission.models import MissionInputParams, MissionResult
from capabilities.developer.autonomous_development_mission.report_generator import MissionReportGenerator
from capabilities.developer.autonomous_development_mission.requirement_analyzer import RequirementAnalyzer
from capabilities.developer.autonomous_development_mission.verifier import MissionVerifier
from capabilities.developer.generate_code_changes.service import GenerateCodeChangesService
from capabilities.developer.install_project_dependency.service import InstallDependencyService
from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams
from capabilities.developer.project_health_check.service import ProjectHealthCheckService
from capabilities.developer.project_snapshot_restore.service import ProjectSnapshotRestoreService
from capabilities.developer.review_code_changes.service import ReviewCodeChangesService
from capabilities.developer.run_project_tests.service import RunProjectTestsService

logger = logging.getLogger("AURA.Capabilities.Mission.Service")


class AutonomousDevelopmentMissionService:
    """
    Service executing autonomous_development_mission workflow.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[MissionConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or MissionConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.req_analyzer = RequirementAnalyzer()
        self.planner = MissionPlanner()
        self.checkpoint_mgr = CheckpointManager(memory_service=memory_service)
        self.health_service = ProjectHealthCheckService(memory_service=memory_service)
        self.code_gen_service = GenerateCodeChangesService(memory_service=memory_service)
        self.dep_service = InstallDependencyService(memory_service=memory_service)
        self.test_service = RunProjectTestsService(memory_service=memory_service)
        self.fix_loop_service = AutomatedCodeFixLoopService(memory_service=memory_service)
        self.review_service = ReviewCodeChangesService(memory_service=memory_service)
        self.verifier = MissionVerifier()
        self.report_generator = MissionReportGenerator()

    async def execute_mission(self, inputs: Dict[str, Any]) -> MissionResult:
        """
        Execute autonomous_development_mission workflow.

        Args:
            inputs: Parameter dictionary.

        Returns:
            MissionResult payload.
        """
        start_time = time.time()
        params = MissionInputParams.from_dict(inputs)
        logger.info(f"Starting autonomous_development_mission for request: '{params.request}'...")
        self._publish_event(MissionEvent.MISSION_STARTED, {"inputs": inputs})

        # 1. Requirement Analysis
        req = self.req_analyzer.analyze_requirement(params.request, params.required_dependencies)
        self._publish_event(MissionEvent.REQUIREMENTS_ANALYZED, req.to_dict())

        # Check Ambiguity
        if req.is_ambiguous:
            logger.warning(f"Mission request '{params.request}' is ambiguous. Clarification requested.")
            self._publish_event(MissionEvent.MISSION_WAITING_FOR_APPROVAL, {"prompt": req.clarification_prompt})
            return MissionResult(
                original_request=params.request,
                goal=req.goal,
                final_status="WAITING_FOR_USER",
                final_report=f"Clarification required: {req.clarification_prompt}",
                status="completed",
                execution_duration=time.time() - start_time,
            )

        # 2. Mission Plan Generation
        plan = self.planner.create_plan(req)
        self._publish_event(MissionEvent.PLAN_CREATED, plan.to_dict())

        # 3. Project Resolution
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
            self._publish_event(MissionEvent.MISSION_FAILED, {"error": err_msg})
            return MissionResult(
                mission_id=plan.mission_id,
                project_path=root_path,
                original_request=params.request,
                final_status="FAILED",
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        proj_name = os.path.basename(root_path)
        self._publish_event(MissionEvent.PROJECT_RESOLVED, {"path": root_path, "name": proj_name})

        completed_steps: List[str] = ["PROJECT_RESOLUTION", "REQUIREMENTS_ANALYZED", "PLAN_CREATED"]
        failed_steps: List[str] = []
        snapshots_list: List[str] = []
        modified_files: List[str] = []
        dependencies_changed: List[str] = []

        # 4. Baseline Analysis
        self._publish_event(MissionEvent.HEALTH_CHECK_STARTED, {"stage": "baseline"})
        health_before_res = await self.health_service.execute_health_check({"project_path": root_path})
        health_before = health_before_res.health_status
        completed_steps.append("BASELINE_ANALYSIS")

        # 5. Snapshot Checkpoint
        base_snap = await self.checkpoint_mgr.create_checkpoint(root_path, plan.mission_id, "pre_implementation")
        snapshots_list.append(base_snap)
        self._publish_event(MissionEvent.SNAPSHOT_CREATED, {"snapshot_id": base_snap})
        completed_steps.append("SNAPSHOT_CREATED")

        # Check preview_only policy mode
        if params.approval_policy == "preview_only":
            return MissionResult(
                mission_id=plan.mission_id,
                project_name=proj_name,
                project_path=root_path,
                original_request=params.request,
                goal=req.goal,
                acceptance_criteria=req.acceptance_criteria,
                completed_steps=completed_steps,
                health_before=health_before,
                health_after=health_before,
                snapshots=snapshots_list,
                execution_duration=time.time() - start_time,
                final_status="WAITING_FOR_USER",
                final_report=f"Preview only: Mission plan created with {len(plan.steps)} steps. Awaiting confirmation to execute.",
                status="completed",
            )

        # 6. Code Generation (Implementation)
        self._publish_event(MissionEvent.IMPLEMENTATION_STARTED, {"request": params.request})
        code_res = await self.code_gen_service.execute_code_changes({
            "project_path": root_path,
            "instruction": params.request,
        })
        modified_files = code_res.modified_files
        self._publish_event(MissionEvent.IMPLEMENTATION_COMPLETED, {"modified": modified_files})
        completed_steps.append("IMPLEMENTING")

        # 7. Dependency Resolution (if required)
        if req.required_dependencies:
            self._publish_event(MissionEvent.DEPENDENCY_TASK_STARTED, {"deps": req.required_dependencies})
            for dep in req.required_dependencies:
                dep_res = await self.dep_service.execute_install_dependency({
                    "project_path": root_path,
                    "package_name": dep,
                })
                if dep_res.status == "completed":
                    dependencies_changed.append(dep)
            self._publish_event(MissionEvent.DEPENDENCY_TASK_COMPLETED, {"deps": dependencies_changed})
            completed_steps.append("DEPENDENCY_RESOLUTION")

        # 8. Testing Phase
        self._publish_event(MissionEvent.TESTING_STARTED, {})
        test_res = await self.test_service.execute_run_tests({
            "project_path": root_path,
            "test_scope": "all",
        })
        test_dict = test_res.to_dict()
        self._publish_event(MissionEvent.TESTING_COMPLETED, test_dict)
        completed_steps.append("TESTING")

        repair_summary: Dict[str, Any] = {}

        # 9. Automated Code Fix Loop (if test failures exist)
        if test_res.tests_failed > 0:
            self._publish_event(MissionEvent.REPAIR_STARTED, {"failed": test_res.tests_failed})
            fix_res = await self.fix_loop_service.execute_fix_loop({
                "project_path": root_path,
                "max_attempts": self.config.max_total_repair_attempts,
            })
            repair_summary = fix_res.to_dict()
            self._publish_event(MissionEvent.REPAIR_COMPLETED, repair_summary)
            completed_steps.append("REPAIRING")

            # Re-run test suite check
            test_res = await self.test_service.execute_run_tests({
                "project_path": root_path,
                "test_scope": "all",
            })
            test_dict = test_res.to_dict()

            if test_res.tests_failed > 0 and fix_res.final_status not in ("SUCCESS", "ALREADY_HEALTHY"):
                logger.warning(f"Repair loop failed to fix tests ({test_res.tests_failed} failures). Rolling back mission...")
                await self.checkpoint_mgr.rollback_to_checkpoint(root_path, base_snap, "Tests failed and unrepairable")
                failed_steps.append("REPAIRING")
                result = MissionResult(
                    mission_id=plan.mission_id,
                    project_name=proj_name,
                    project_path=root_path,
                    original_request=params.request,
                    goal=req.goal,
                    acceptance_criteria=req.acceptance_criteria,
                    completed_steps=completed_steps,
                    failed_steps=failed_steps,
                    test_summary=test_dict,
                    repair_summary=repair_summary,
                    health_before=health_before,
                    health_after=health_before,
                    snapshots=snapshots_list,
                    execution_duration=time.time() - start_time,
                    final_status="FAILED",
                    final_report="Mission failed: Code changes caused test failures that could not be repaired automatically. Project rolled back to pre-mission baseline snapshot.",
                    status="completed",
                )
                self._publish_event(MissionEvent.MISSION_FAILED, result.to_dict())
                return result

        # 10. Code Review Phase
        self._publish_event(MissionEvent.REVIEW_STARTED, {})
        review_res = await self.review_service.execute_review_code({"project_path": root_path})
        review_dict = review_res.to_dict()
        self._publish_event(MissionEvent.REVIEW_COMPLETED, review_dict)
        completed_steps.append("REVIEWING")

        has_critical_findings = any(f.get("severity") in ("CRITICAL", "HIGH") for f in review_res.findings) if review_res.findings else (review_res.overall_risk in ("CRITICAL", "HIGH"))

        if has_critical_findings:
            logger.warning(f"Code review produced critical/high security findings. Halting mission completion.")
            self._publish_event(MissionEvent.MISSION_WAITING_FOR_APPROVAL, {"review": review_dict})
            result = MissionResult(
                mission_id=plan.mission_id,
                project_name=proj_name,
                project_path=root_path,
                original_request=params.request,
                goal=req.goal,
                acceptance_criteria=req.acceptance_criteria,
                completed_steps=completed_steps,
                modified_files=modified_files,
                dependencies_changed=dependencies_changed,
                test_summary=test_dict,
                repair_summary=repair_summary,
                review_summary=review_dict,
                health_before=health_before,
                health_after=health_before,
                snapshots=snapshots_list,
                execution_duration=time.time() - start_time,
                final_status="WAITING_FOR_USER",
                final_report="Mission code review identified CRITICAL or HIGH security findings. User review required before committing.",
                status="completed",
            )
            return result

        # 11. Final Health Check Phase
        self._publish_event(MissionEvent.HEALTH_CHECK_STARTED, {"stage": "final"})
        health_after_res = await self.health_service.execute_health_check({"project_path": root_path})
        health_after = health_after_res.health_status
        self._publish_event(MissionEvent.HEALTH_CHECK_COMPLETED, {"health": health_after})
        completed_steps.append("HEALTH_CHECK")

        # 12. Goal Verification
        self._publish_event(MissionEvent.VERIFICATION_STARTED, {})
        is_verified, evidence = await self.verifier.verify_mission(
            mission_id=plan.mission_id,
            goal=req.goal,
            test_failed_count=test_res.tests_failed,
            review_has_critical=has_critical_findings,
            final_status="SUCCESS",
        )
        self._publish_event(MissionEvent.GOAL_VERIFIED, evidence)
        completed_steps.append("VERIFYING")

        total_duration = time.time() - start_time

        result = MissionResult(
            mission_id=plan.mission_id,
            project_name=proj_name,
            project_path=root_path,
            original_request=params.request,
            goal=req.goal,
            acceptance_criteria=req.acceptance_criteria,
            completed_steps=completed_steps,
            failed_steps=failed_steps,
            modified_files=modified_files,
            dependencies_changed=dependencies_changed,
            test_summary=test_dict,
            repair_summary=repair_summary,
            review_summary=review_dict,
            health_before=health_before,
            health_after=health_after,
            verification_evidence=evidence,
            snapshots=snapshots_list,
            execution_duration=total_duration,
            final_status="SUCCESS" if is_verified else "SUCCESS_WITH_WARNINGS",
            status="completed",
        )

        result.final_report = self.report_generator.generate_report(result)

        # 13. Record Operational Mission Memory
        if self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=params.request,
                    goal=root_path,
                    status=result.status,
                    capability_usage=["autonomous_development_mission"],
                    verification_evidence=result.to_dict(),
                )
            except Exception as e:
                logger.warning(f"Failed to record autonomous_development_mission in Mission Memory: {e}")

        self._publish_event(MissionEvent.MISSION_COMPLETED, result.to_dict())
        logger.info(f"Successfully completed autonomous_development_mission ({plan.mission_id}) for '{proj_name}' in {total_duration:.3f}s!")
        return result

    def _publish_event(self, event: MissionEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish autonomous_development_mission event '{event.value}': {e}")

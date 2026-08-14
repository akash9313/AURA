"""
debug_project Service Implementation.
Orchestrates complete OBSERVE -> DIAGNOSE -> PLAN -> PROPOSE/EXECUTE SAFE FIX -> TEST -> VERIFY -> REPORT pipeline.
Includes safety boundaries, git checkpoints, atomic patch reverts, and Mission Memory integration.
"""

import asyncio
import logging
import time
from typing import Any, Dict, List, Optional

from capabilities.developer.debug_project.configuration import DebugProjectConfig
from capabilities.developer.debug_project.events import DebugProjectEvent
from capabilities.developer.debug_project.fix_planner import FixPlanner
from capabilities.developer.debug_project.models import (
    DebugInputParams,
    DebugProjectResult,
    DiagnosticReport,
    FixPlan,
    PatchRecord,
)
from capabilities.developer.debug_project.patch_manager import PatchManager
from capabilities.developer.debug_project.project_analyzer import ProjectAnalyzer
from capabilities.developer.debug_project.test_runner import TestRunner
from capabilities.developer.debug_project.verifier import DebugVerifier

logger = logging.getLogger("AURA.Capabilities.DebugProject.Service")


class DebugProjectService:
    """
    Service executing debug_project capability workflow.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[DebugProjectConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or DebugProjectConfig()
        self.memory_service = memory_service
        self.analyzer = ProjectAnalyzer(memory_service=memory_service)
        self.planner = FixPlanner()
        self.patch_manager = PatchManager(config=self.config)
        self.test_runner = TestRunner()
        self.verifier = DebugVerifier()

    async def execute_debug_project(self, inputs: Dict[str, Any]) -> DebugProjectResult:
        """
        Execute debug_project workflow.

        Args:
            inputs: Parameter dictionary.

        Returns:
            DebugProjectResult object.
        """
        start_time = time.time()
        params = DebugInputParams.from_dict(inputs)
        logger.info(f"Starting debug_project capability for inputs: {inputs}...")
        self._publish_event(DebugProjectEvent.CAPABILITY_STARTED, {"inputs": inputs})

        recovery_attempts = 0

        # Step 1: OBSERVE & DIAGNOSE
        self._publish_event(DebugProjectEvent.PROJECT_ANALYSIS_STARTED, {"inputs": inputs})
        try:
            meta, diagnostic = await self.analyzer.analyze_and_reproduce(
                project_path=params.project_path,
                project_name=params.project_name,
            )
        except Exception as e:
            err_msg = f"Project analysis failed: {e}"
            logger.error(err_msg)
            self._publish_event(DebugProjectEvent.CAPABILITY_FAILED, {"error": err_msg})
            return DebugProjectResult(
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        self._publish_event(DebugProjectEvent.DIAGNOSTIC_CREATED, diagnostic.to_dict())
        self._publish_event(DebugProjectEvent.ROOT_CAUSE_IDENTIFIED, {"root_cause": diagnostic.likely_root_cause})

        # Step 2: PLAN FIX
        fix_plan = self.planner.plan_fix(meta.root_path, diagnostic)
        self._publish_event(DebugProjectEvent.FIX_PLAN_CREATED, fix_plan.to_dict())

        # Step 3: CONFIDENCE / APPROVAL CHECK
        if diagnostic.confidence_score < self.config.min_auto_confidence or not params.auto_apply:
            logger.info(f"Low confidence ({diagnostic.confidence_score:.2f}) or auto_apply=False. Requesting fix approval...")
            self._publish_event(DebugProjectEvent.FIX_APPROVAL_REQUIRED, {
                "diagnosis": diagnostic.to_dict(),
                "plan": fix_plan.to_dict(),
            })
            # Return diagnostic report for user approval without mutating files
            return DebugProjectResult(
                project_name=meta.project_name,
                project_path=meta.root_path,
                problem_description=params.problem_description or diagnostic.message,
                diagnosis=diagnostic,
                root_cause=diagnostic.likely_root_cause,
                confidence=diagnostic.confidence_score,
                status="approval_required",
                patch_summary=f"Proposed plan: {fix_plan.proposed_change}",
                execution_duration=time.time() - start_time,
            )

        # Step 4: CREATE CHECKPOINT & EXECUTE SAFE FIX
        checkpoint_desc = self.patch_manager.create_checkpoint(meta.root_path)

        applied_patches: List[PatchRecord] = []
        is_verified = False
        test_results: Dict[str, Any] = {}

        for attempt in range(self.config.max_fix_retries):
            try:
                applied_patches = self.patch_manager.apply_plan(meta.root_path, fix_plan)
                self._publish_event(DebugProjectEvent.PATCH_APPLIED, {"count": len(applied_patches)})

                # Step 5: TEST
                self._publish_event(DebugProjectEvent.TEST_STARTED, {"command": diagnostic.command})
                is_resolved, test_results = await self.test_runner.run_post_patch_validation(meta.root_path, diagnostic)
                self._publish_event(DebugProjectEvent.TEST_COMPLETED, test_results)

                if is_resolved:
                    is_verified = True
                    break
                else:
                    recovery_attempts += 1
                    logger.warning(f"Patch attempt {attempt + 1} did not resolve error. Reverting patch...")
                    self.patch_manager.revert_patches(applied_patches)
                    self._publish_event(DebugProjectEvent.PATCH_REVERTED, {"attempt": attempt + 1})

            except Exception as e:
                recovery_attempts += 1
                logger.warning(f"Patch attempt {attempt + 1} exception: {e}")
                self.patch_manager.revert_patches(applied_patches)
                self._publish_event(DebugProjectEvent.PATCH_REVERTED, {"error": str(e)})

        # Step 6: VERIFY & REPORT
        evidence = await self.verifier.verify_fix(meta.project_name, diagnostic.error_id, test_results)
        self._publish_event(DebugProjectEvent.FIX_VERIFIED, evidence)

        total_duration = time.time() - start_time
        mod_files = [p.file_path for p in applied_patches]

        result = DebugProjectResult(
            project_name=meta.project_name,
            project_path=meta.root_path,
            problem_description=params.problem_description or diagnostic.message,
            diagnosis=diagnostic,
            root_cause=diagnostic.likely_root_cause,
            confidence=diagnostic.confidence_score,
            modified_files=mod_files,
            patch_summary=fix_plan.proposed_change,
            tests_run=[test_results.get("command_run", diagnostic.command)],
            test_results=test_results,
            verification_evidence=evidence,
            recovery_attempts=recovery_attempts,
            git_checkpoint=checkpoint_desc,
            status="completed" if is_verified else "failed",
        )

        # Step 7: Record Operational Experience in Mission Memory
        if is_verified and self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Debug project {meta.project_name}",
                    goal=meta.root_path,
                    status="completed",
                    capability_usage=["debug_project"],
                    verification_evidence=evidence,
                    reflection_report={"lessons_learned": [f"Fixed {diagnostic.error_type} via {fix_plan.proposed_change}"]},
                )
            except Exception as e:
                logger.warning(f"Failed to record debug_project experience in Mission Memory: {e}")

        self._publish_event(DebugProjectEvent.CAPABILITY_COMPLETED, result.to_dict())
        logger.info(f"Debug Project completed for '{meta.project_name}' (status: {result.status}) in {total_duration:.3f}s!")
        return result

    def _publish_event(self, event: DebugProjectEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish debug_project event '{event.value}': {e}")

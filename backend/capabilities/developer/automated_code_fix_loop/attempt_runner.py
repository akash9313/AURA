"""
Attempt Runner for automated_code_fix_loop capability.
Orchestrates a single repair attempt: diagnosis -> snapshot -> patch -> review -> test -> regression check / rollback.
"""

import logging
import os
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

from capabilities.developer.automated_code_fix_loop.configuration import FixLoopConfig
from capabilities.developer.automated_code_fix_loop.diagnosis_collector import DiagnosisCollector
from capabilities.developer.automated_code_fix_loop.models import AttemptRecord, FixLoopInputParams
from capabilities.developer.automated_code_fix_loop.patch_policy import PatchPolicy
from capabilities.developer.automated_code_fix_loop.rollback_manager import RollbackManager
from capabilities.developer.generate_code_changes.service import GenerateCodeChangesService
from capabilities.developer.project_snapshot_restore.service import ProjectSnapshotRestoreService
from capabilities.developer.review_code_changes.service import ReviewCodeChangesService
from capabilities.developer.run_project_tests.service import RunProjectTestsService

logger = logging.getLogger("AURA.Capabilities.FixLoop.AttemptRunner")


class AttemptRunner:
    """
    Executes a single repair attempt in the bounded loop.
    """

    def __init__(
        self,
        config: FixLoopConfig = None,
        memory_service: Any = None,
    ):
        self.config = config or FixLoopConfig()
        self.memory_service = memory_service
        self.diagnosis_collector = DiagnosisCollector(memory_service=memory_service)
        self.patch_policy = PatchPolicy(config=self.config)
        self.snapshot_service = ProjectSnapshotRestoreService(memory_service=memory_service)
        self.code_gen_service = GenerateCodeChangesService(memory_service=memory_service)
        self.review_service = ReviewCodeChangesService(memory_service=memory_service)
        self.test_service = RunProjectTestsService(memory_service=memory_service)
        self.rollback_manager = RollbackManager(memory_service=memory_service)

    async def execute_attempt(
        self,
        root_path: str,
        attempt_number: int,
        baseline_test_result: Dict[str, Any],
        params: FixLoopInputParams,
    ) -> AttemptRecord:
        """
        Execute attempt workflow.

        Returns:
            AttemptRecord payload.
        """
        start_time = time.time()
        attempt_id = f"att_{attempt_number}_{uuid.uuid4().hex[:6]}"
        logger.info(f"Starting repair attempt #{attempt_number} ({attempt_id}) for '{root_path}'...")

        failures_before = baseline_test_result.get("failures", [])

        # 1. Collect Diagnosis
        diagnosis = await self.diagnosis_collector.collect_diagnosis(root_path, failures_before, attempt_number)
        confidence = float(diagnosis.get("confidence", 0.85))
        affected_files = diagnosis.get("affected_files", [])

        # 2. Evaluate Patch Safety Policy
        is_safe, policy_reason = self.patch_policy.evaluate_patch_safety(
            confidence=confidence,
            affected_files=affected_files,
            patch_content=str(diagnosis.get("proposed_fix", "")),
            diagnosis_risk=diagnosis.get("risk", "LOW"),
        )

        if not is_safe and params.policy_mode == "automatic":
            logger.warning(f"Attempt #{attempt_number} rejected by policy: {policy_reason}")
            return AttemptRecord(
                attempt_id=attempt_id,
                attempt_number=attempt_number,
                diagnosis=diagnosis,
                confidence=confidence,
                affected_files=affected_files,
                patch_summary=f"Rejected by patch policy: {policy_reason}",
                status="MANUAL_REVIEW_REQUIRED",
                duration=time.time() - start_time,
            )

        # 3. Create Pre-Attempt Recovery Snapshot
        snap_res = await self.snapshot_service.execute_snapshot_action({
            "action": "create",
            "project_path": root_path,
        })
        snapshot_id = snap_res.snapshot_id

        # Check preview_only mode
        if params.policy_mode == "preview_only":
            return AttemptRecord(
                attempt_id=attempt_id,
                attempt_number=attempt_number,
                diagnosis=diagnosis,
                confidence=confidence,
                affected_files=affected_files,
                patch_summary="Preview only - no files modified.",
                snapshot_id=snapshot_id,
                status="PREVIEW_ONLY",
                duration=time.time() - start_time,
            )

        # 4. Apply Code Fix
        fix_description = diagnosis.get("proposed_fix", {}).get("description") or f"Fix test failures in {root_path}"
        code_res = await self.code_gen_service.execute_code_changes({
            "project_path": root_path,
            "instruction": fix_description,
        })

        # 5. Perform Code Review
        review_res = await self.review_service.execute_review_code({
            "project_path": root_path,
        })

        # Check Critical/High review findings
        has_critical_findings = False
        if review_res and review_res.findings:
            has_critical_findings = any(f.get("severity") in ("CRITICAL", "HIGH") for f in review_res.findings)
        elif review_res and review_res.overall_risk in ("CRITICAL", "HIGH"):
            has_critical_findings = True

        if has_critical_findings:
            logger.warning(f"Attempt #{attempt_number} generated critical review findings. Triggering rollback...")
            rb_ok, rb_dict = await self.rollback_manager.rollback_attempt(root_path, snapshot_id, "Critical review vulnerability detected")
            return AttemptRecord(
                attempt_id=attempt_id,
                attempt_number=attempt_number,
                diagnosis=diagnosis,
                confidence=confidence,
                affected_files=affected_files,
                patch_summary=code_res.patch_summary,
                snapshot_id=snapshot_id,
                review_result=review_res.to_dict(),
                tests_before=baseline_test_result,
                status="ROLLBACK",
                rollback_result=rb_dict,
                duration=time.time() - start_time,
            )

        # 6. Re-Run Tests
        test_after = await self.test_service.execute_run_tests({
            "project_path": root_path,
            "test_scope": "all",
        })
        test_after_dict = test_after.to_dict()

        # 7. Regression Check
        if test_after.tests_failed > 0:
            logger.warning(f"Attempt #{attempt_number} failed tests ({test_after.tests_failed} failures remaining). Triggering rollback...")
            rb_ok, rb_dict = await self.rollback_manager.rollback_attempt(root_path, snapshot_id, f"Tests failed ({test_after.tests_failed} failures)")
            return AttemptRecord(
                attempt_id=attempt_id,
                attempt_number=attempt_number,
                diagnosis=diagnosis,
                confidence=confidence,
                affected_files=affected_files,
                patch_summary=code_res.patch_summary,
                snapshot_id=snapshot_id,
                review_result=review_res.to_dict(),
                tests_before=baseline_test_result,
                tests_after=test_after_dict,
                status="FAILED",
                rollback_result=rb_dict,
                duration=time.time() - start_time,
            )

        # Success!
        logger.info(f"Attempt #{attempt_number} succeeded cleanly!")
        return AttemptRecord(
            attempt_id=attempt_id,
            attempt_number=attempt_number,
            diagnosis=diagnosis,
            confidence=confidence,
            affected_files=affected_files,
            patch_summary=code_res.patch_summary,
            snapshot_id=snapshot_id,
            review_result=review_res.to_dict(),
            tests_before=baseline_test_result,
            tests_after=test_after_dict,
            verification_result={"success": True},
            status="SUCCEEDED",
            duration=time.time() - start_time,
        )

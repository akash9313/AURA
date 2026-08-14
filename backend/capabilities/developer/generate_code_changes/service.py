"""
generate_code_changes Service Implementation.
Orchestrates targeted project analysis, architecture detection, file selection, change planning,
code generation, patch application with backup checkpoints, syntax validation, rollback on failure,
empirical verification, and Mission Memory recording.
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, Optional

from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams
from capabilities.developer.generate_code_changes.architecture_analyzer import ArchitectureAnalyzer
from capabilities.developer.generate_code_changes.change_planner import ChangePlanner
from capabilities.developer.generate_code_changes.code_generator import CodeGenerator
from capabilities.developer.generate_code_changes.configuration import GenerateCodeConfig
from capabilities.developer.generate_code_changes.events import GenerateCodeEvent
from capabilities.developer.generate_code_changes.file_selector import FileSelector
from capabilities.developer.generate_code_changes.models import GenerateCodeInputParams, GenerateCodeResult
from capabilities.developer.generate_code_changes.patch_manager import PatchManager, PathTraversalError, ProtectedFileError
from capabilities.developer.generate_code_changes.validation_runner import ValidationRunner
from capabilities.developer.generate_code_changes.verifier import CodeChangeVerifier

logger = logging.getLogger("AURA.Capabilities.GenerateCode.Service")


class GenerateCodeChangesService:
    """
    Service executing generate_code_changes capability workflow.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[GenerateCodeConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or GenerateCodeConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.arch_analyzer = ArchitectureAnalyzer()
        self.file_selector = FileSelector()
        self.planner = ChangePlanner()
        self.generator = CodeGenerator()
        self.patch_manager = PatchManager(config=self.config)
        self.validator = ValidationRunner()
        self.verifier = CodeChangeVerifier()

    async def execute_generate_code(self, inputs: Dict[str, Any]) -> GenerateCodeResult:
        """
        Execute generate_code_changes workflow.

        Args:
            inputs: Parameter dictionary.

        Returns:
            GenerateCodeResult object.
        """
        start_time = time.time()
        params = GenerateCodeInputParams.from_dict(inputs)
        logger.info(f"Starting generate_code_changes for inputs: {inputs}...")
        self._publish_event(GenerateCodeEvent.CAPABILITY_STARTED, {"inputs": inputs})

        # 1. Resolve & Validate Project Directory
        if params.project_path and os.path.exists(params.project_path):
            root_path = os.path.abspath(params.project_path)
            meta, candidates = None, []
        else:
            open_params = OpenProjectInputParams(project_name=params.project_path, absolute_path=params.project_path)
            meta, candidates = self.locator.locate_project(open_params)
            root_path = meta.root_path if meta else os.getcwd()
            root_path = os.path.abspath(root_path)

        if not os.path.isdir(root_path):
            err_msg = f"Project directory '{root_path}' does not exist!"
            logger.error(err_msg)
            self._publish_event(GenerateCodeEvent.CAPABILITY_FAILED, {"error": err_msg})
            return GenerateCodeResult(
                project_path=root_path,
                requested_change=params.requested_change,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        proj_name = os.path.basename(root_path)
        self._publish_event(GenerateCodeEvent.PROJECT_ANALYSIS_STARTED, {"path": root_path})

        # 2. Inspect Architecture
        arch = self.arch_analyzer.analyze_architecture(root_path)
        self._publish_event(GenerateCodeEvent.PROJECT_ANALYZED, arch)

        # 3. Select Target Files & Generate ChangePlan
        files_create_rel, files_modify_rel = self.file_selector.select_files(
            root_path=root_path,
            prompt=params.requested_change,
            architecture=arch,
            explicit_target_files=params.target_files,
        )

        plan = self.planner.create_change_plan(
            prompt=params.requested_change,
            architecture=arch,
            files_to_create=files_create_rel,
            files_to_modify=files_modify_rel,
        )
        self._publish_event(GenerateCodeEvent.CHANGE_PLAN_CREATED, {
            "risk": plan.risk_level,
            "confidence": plan.confidence,
            "create": plan.files_to_create,
            "modify": plan.files_to_modify,
        })

        # 4. Check Ambiguity / Low Confidence Guard
        if plan.confidence < self.config.confidence_threshold:
            err_msg = f"Requested change '{params.requested_change}' is ambiguous. Please clarify target features."
            logger.warning(err_msg)
            self._publish_event(GenerateCodeEvent.CAPABILITY_COMPLETED, {"status": "clarification_required", "message": err_msg})
            return GenerateCodeResult(
                project_name=proj_name,
                project_path=root_path,
                requested_change=params.requested_change,
                confidence=plan.confidence,
                risk_level=plan.risk_level,
                status="clarification_required",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        # 5. Check Dependency Requirements Guard
        if plan.dependencies_required:
            logger.info(f"New dependencies required for feature: {plan.dependencies_required}")
            return GenerateCodeResult(
                project_name=proj_name,
                project_path=root_path,
                requested_change=params.requested_change,
                dependencies_required=plan.dependencies_required,
                confidence=plan.confidence,
                risk_level=plan.risk_level,
                status="dependency_required",
                error=f"Dependencies required: {plan.dependencies_required}. Please run install_project_dependency.",
                execution_duration=time.time() - start_time,
            )

        # 6. Generate Code Content
        self._publish_event(GenerateCodeEvent.PATCH_GENERATION_STARTED, {})
        code_create_dict: Dict[str, str] = {}
        code_modify_dict: Dict[str, str] = {}

        for f_c in plan.files_to_create:
            code_create_dict[f_c] = self.generator.generate_code_for_file(
                root_path=root_path,
                rel_path=f_c,
                prompt=params.requested_change,
                architecture=arch,
                is_new_file=True,
            )

        for f_m in plan.files_to_modify:
            code_modify_dict[f_m] = self.generator.generate_code_for_file(
                root_path=root_path,
                rel_path=f_m,
                prompt=params.requested_change,
                architecture=arch,
                is_new_file=False,
            )

        self._publish_event(GenerateCodeEvent.PATCH_GENERATED, {
            "created": list(code_create_dict.keys()),
            "modified": list(code_modify_dict.keys()),
        })

        # 7. Preview Mode Guard
        if params.preview:
            return GenerateCodeResult(
                project_name=proj_name,
                project_path=root_path,
                requested_change=params.requested_change,
                files_created=list(code_create_dict.keys()),
                files_modified=list(code_modify_dict.keys()),
                patch_summary=f"Preview ready for {len(code_create_dict) + len(code_modify_dict)} files.",
                confidence=plan.confidence,
                risk_level=plan.risk_level,
                status="preview_ready",
                execution_duration=time.time() - start_time,
            )

        # 8. High Risk Confirmation Guard
        if plan.risk_level == "high" and not params.auto_confirm:
            confirm_msg = f"High-risk code change requested for '{proj_name}'. Apply patch?"
            logger.info(confirm_msg)
            self._publish_event(GenerateCodeEvent.CHANGE_CONFIRMATION_REQUIRED, {"message": confirm_msg})
            return GenerateCodeResult(
                project_name=proj_name,
                project_path=root_path,
                requested_change=params.requested_change,
                files_created=list(code_create_dict.keys()),
                files_modified=list(code_modify_dict.keys()),
                confidence=plan.confidence,
                risk_level="high",
                status="confirmation_required",
                error=confirm_msg,
                execution_duration=time.time() - start_time,
            )

        # 9. Apply Patches with Backup Checkpointing
        try:
            ok_patch, created_applied, modified_applied, patch_log = self.patch_manager.apply_patches(
                root_path=root_path,
                files_to_create=code_create_dict,
                files_to_modify=code_modify_dict,
                preview=params.preview,
            )
        except (PathTraversalError, ProtectedFileError, Exception) as e:
            err_msg = f"Patch execution failed: {e}"
            logger.error(err_msg)
            self._publish_event(GenerateCodeEvent.CAPABILITY_FAILED, {"error": err_msg})
            return GenerateCodeResult(
                project_name=proj_name,
                project_path=root_path,
                requested_change=params.requested_change,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        if not ok_patch:
            self._publish_event(GenerateCodeEvent.CAPABILITY_FAILED, {"error": patch_log})
            return GenerateCodeResult(
                project_name=proj_name,
                project_path=root_path,
                requested_change=params.requested_change,
                status="failed",
                error=patch_log,
                execution_duration=time.time() - start_time,
            )

        self._publish_event(GenerateCodeEvent.PATCH_APPLIED, {"created": created_applied, "modified": modified_applied})

        # 10. Code Validation Runner (Syntax AST)
        self._publish_event(GenerateCodeEvent.VALIDATION_STARTED, {})
        ok_val, val_details = self.validator.validate_code_changes(
            root_path=root_path,
            files_created=created_applied,
            files_modified=modified_applied,
        )

        if not ok_val:
            logger.error("Code syntax validation failed. Triggering automatic rollback...")
            self.patch_manager.revert_patches()
            self._publish_event(GenerateCodeEvent.PATCH_REVERTED, {"reason": "Syntax validation failure"})
            return GenerateCodeResult(
                project_name=proj_name,
                project_path=root_path,
                requested_change=params.requested_change,
                validation_results=val_details,
                rollback_available=True,
                status="failed",
                error="Syntax validation failed. Reverted code modifications.",
                execution_duration=time.time() - start_time,
            )

        # 11. Empirical Verification
        is_verified, evidence = await self.verifier.verify_code_changes(
            root_path=root_path,
            prompt=params.requested_change,
            files_created=created_applied,
            files_modified=modified_applied,
            preview=params.preview,
        )
        self._publish_event(GenerateCodeEvent.CHANGE_VERIFIED, evidence)

        total_duration = time.time() - start_time

        result = GenerateCodeResult(
            project_name=proj_name,
            project_path=root_path,
            requested_change=params.requested_change,
            files_created=created_applied,
            files_modified=modified_applied,
            dependencies_required=plan.dependencies_required,
            patch_summary=f"Successfully implemented change in {len(created_applied) + len(modified_applied)} files.",
            validation_results=val_details,
            verification_evidence=evidence,
            risk_level=plan.risk_level,
            confidence=plan.confidence,
            rollback_available=True,
            execution_duration=total_duration,
            status="completed" if is_verified else "failed",
        )

        # 12. Record Operational Memory
        if is_verified and self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=params.requested_change,
                    goal=root_path,
                    status="completed",
                    capability_usage=["generate_code_changes"],
                    verification_evidence=evidence,
                )
            except Exception as e:
                logger.warning(f"Failed to record generate_code_changes experience in Mission Memory: {e}")

        self._publish_event(GenerateCodeEvent.CAPABILITY_COMPLETED, result.to_dict())
        logger.info(f"Successfully executed generate_code_changes for '{proj_name}' in {total_duration:.3f}s!")
        return result

    def _publish_event(self, event: GenerateCodeEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish generate_code_changes event '{event.value}': {e}")

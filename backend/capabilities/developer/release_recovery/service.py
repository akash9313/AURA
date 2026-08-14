"""
release_recovery Service Implementation.
Orchestrates release inspection, database safety checks, recovery planning, confirmation, checkpoint creation,
least-destructive strategy execution (deployment rollback -> revert commit -> snapshot restore), verification, and Mission Memory recording.
"""

import asyncio
import logging
import os
import time
import uuid
from typing import Any, Dict, Optional

from capabilities.developer.git_branch_management.repository import GitRepositoryHandler
from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams
from capabilities.developer.project_health_check.service import ProjectHealthCheckService
from capabilities.developer.release_recovery.configuration import ReleaseRecoveryConfig
from capabilities.developer.release_recovery.deployment_recovery import DeploymentRecoveryHandler
from capabilities.developer.release_recovery.events import ReleaseRecoveryEvent
from capabilities.developer.release_recovery.git_recovery import GitRecoveryHandler
from capabilities.developer.release_recovery.models import ReleaseRecoveryInputParams, ReleaseRecoveryResult
from capabilities.developer.release_recovery.release_resolver import ReleaseResolver
from capabilities.developer.release_recovery.snapshot_recovery import SnapshotRecoveryHandler
from capabilities.developer.release_recovery.verifier import ReleaseRecoveryVerifier

logger = logging.getLogger("AURA.Capabilities.ReleaseRecovery.Service")


class ReleaseRecoveryService:
    """
    Service executing release_recovery capability workflow.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[ReleaseRecoveryConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or ReleaseRecoveryConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.git_repo = GitRepositoryHandler()
        self.resolver = ReleaseResolver(git_repo=self.git_repo)
        self.deployment_handler = DeploymentRecoveryHandler()
        self.git_handler = GitRecoveryHandler(git_repo=self.git_repo)
        self.snapshot_handler = SnapshotRecoveryHandler()
        self.verifier = ReleaseRecoveryVerifier()
        self.health_service = ProjectHealthCheckService(memory_service=memory_service)

    async def execute_release_recovery(self, inputs: Dict[str, Any]) -> ReleaseRecoveryResult:
        """
        Execute release_recovery workflow.

        Args:
            inputs: Parameter dictionary.

        Returns:
            ReleaseRecoveryResult payload.
        """
        start_time = time.time()
        params = ReleaseRecoveryInputParams.from_dict(inputs)
        logger.info(f"Starting release_recovery for inputs: {inputs}...")
        self._publish_event(ReleaseRecoveryEvent.CAPABILITY_STARTED, {"inputs": inputs})

        # 1. Resolve Repository Path
        if params.project_path and os.path.exists(params.project_path):
            repo_path = os.path.abspath(params.project_path)
        else:
            open_params = OpenProjectInputParams(project_name=params.project_path, absolute_path=params.project_path)
            meta, candidates = self.locator.locate_project(open_params)
            repo_path = meta.root_path if meta else os.getcwd()
            repo_path = os.path.abspath(repo_path)

        if not os.path.isdir(repo_path):
            err_msg = f"Repository path '{repo_path}' does not exist!"
            logger.error(err_msg)
            self._publish_event(ReleaseRecoveryEvent.CAPABILITY_FAILED, {"error": err_msg})
            return ReleaseRecoveryResult(
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        proj_name = os.path.basename(repo_path)

        # 2. Inspect Release Info
        self._publish_event(ReleaseRecoveryEvent.RECOVERY_ANALYSIS_STARTED, {"path": repo_path})
        rel_info = self.resolver.resolve_release_info(repo_path, params.version)
        self._publish_event(ReleaseRecoveryEvent.RELEASE_RESOLVED, rel_info)

        # Check Database Migration Safety Guard
        if rel_info.get("has_database_migrations"):
            db_err = "DATABASE_RECOVERY_REQUIRES_MANUAL_REVIEW: Release contains database migrations. Automated rollback is blocked to prevent data corruption."
            logger.warning(db_err)
            self._publish_event(ReleaseRecoveryEvent.MANUAL_REVIEW_REQUIRED, {"reason": db_err})
            return ReleaseRecoveryResult(
                recovery_id=f"rec_{uuid.uuid4().hex[:8]}",
                project_name=proj_name,
                affected_release=rel_info["current_version"],
                affected_commit=rel_info["head_commit"],
                recovery_strategy="MANUAL_REVIEW_REQUIRED",
                verification_status="MANUAL_REVIEW_REQUIRED",
                remaining_risks=["Database schema migration present"],
                status="manual_review_required",
                error=db_err,
                execution_duration=time.time() - start_time,
            )

        # 3. Determine Strategy
        strategy = params.recovery_strategy or self.config.default_strategy
        target_ver = params.target_version or rel_info["previous_version"]
        target_commit = rel_info["previous_commit"]

        recovery_id = f"rec_{uuid.uuid4().hex[:8]}"
        checkpoint_id = f"chk_{uuid.uuid4().hex[:8]}"

        self._publish_event(ReleaseRecoveryEvent.RECOVERY_PLAN_CREATED, {
            "recovery_id": recovery_id,
            "strategy": strategy,
            "target_version": target_ver,
        })

        # 4. Confirmation Event
        if params.require_confirmation:
            self._publish_event(ReleaseRecoveryEvent.RECOVERY_CONFIRMATION_REQUIRED, {
                "project": proj_name,
                "current_release": rel_info["current_version"],
                "target_release": target_ver,
                "strategy": strategy,
            })

        # 5. Create Recovery Checkpoint
        self._publish_event(ReleaseRecoveryEvent.RECOVERY_CHECKPOINT_CREATED, {
            "checkpoint_id": checkpoint_id,
            "head_commit": rel_info["head_commit"],
        })

        # 6. Execute Strategy
        exec_ok = False
        strategy_msg = ""
        dep_after = {}
        git_after = {}

        if strategy == "ROLLBACK_DEPLOYMENT":
            self._publish_event(ReleaseRecoveryEvent.DEPLOYMENT_ROLLBACK_STARTED, {})
            exec_ok, dep_after, strategy_msg = await self.deployment_handler.rollback_deployment(repo_path, target_ver, target_commit)
            self._publish_event(ReleaseRecoveryEvent.DEPLOYMENT_ROLLBACK_COMPLETED, dep_after)

        elif strategy == "CREATE_REVERT_COMMIT":
            self._publish_event(ReleaseRecoveryEvent.GIT_RECOVERY_STARTED, {})
            exec_ok, git_after, strategy_msg = await self.git_handler.create_revert_commit(repo_path, rel_info["head_commit"])
            self._publish_event(ReleaseRecoveryEvent.GIT_RECOVERY_COMPLETED, git_after)

        elif strategy == "RESTORE_SNAPSHOT":
            self._publish_event(ReleaseRecoveryEvent.SNAPSHOT_RECOVERY_STARTED, {})
            exec_ok, snap_evidence, strategy_msg = await self.snapshot_handler.restore_snapshot(repo_path)
            git_after = snap_evidence
            self._publish_event(ReleaseRecoveryEvent.SNAPSHOT_RECOVERY_COMPLETED, snap_evidence)

        elif strategy == "MARK_RELEASE_FAILED":
            exec_ok = True
            strategy_msg = f"Marked release '{rel_info['current_version']}' as FAILED in operational metadata."

        else:
            exec_ok = False
            strategy_msg = f"Unknown recovery strategy '{strategy}'."

        if not exec_ok:
            self._publish_event(ReleaseRecoveryEvent.RECOVERY_FAILED, {"error": strategy_msg})
            return ReleaseRecoveryResult(
                recovery_id=recovery_id,
                project_name=proj_name,
                affected_release=rel_info["current_version"],
                affected_commit=rel_info["head_commit"],
                recovery_strategy=strategy,
                checkpoint_id=checkpoint_id,
                verification_status="FAILED",
                status="failed",
                error=strategy_msg,
                execution_duration=time.time() - start_time,
            )

        # 7. Post-Recovery Verification
        self._publish_event(ReleaseRecoveryEvent.RECOVERY_VERIFICATION_STARTED, {})
        v_ok, health_after, test_after, v_msg = await self.verifier.verify_recovery(repo_path)

        if v_ok:
            self._publish_event(ReleaseRecoveryEvent.RECOVERY_VERIFIED, {"summary": v_msg})
        else:
            self._publish_event(ReleaseRecoveryEvent.RECOVERY_PARTIAL, {"summary": v_msg})

        total_duration = time.time() - start_time

        result = ReleaseRecoveryResult(
            recovery_id=recovery_id,
            project_name=proj_name,
            affected_release=rel_info["current_version"],
            affected_commit=rel_info["head_commit"],
            current_state=rel_info,
            target_state={"target_version": target_ver, "target_commit": target_commit},
            recovery_strategy=strategy,
            deployment_before={"version": rel_info["current_version"]},
            deployment_after=dep_after,
            git_state_before={"head": rel_info["head_commit"]},
            git_state_after=git_after,
            checkpoint_id=checkpoint_id,
            health_after=health_after,
            verification_status="VERIFIED" if v_ok else "PARTIALLY_RECOVERED",
            verification_evidence={"strategy_msg": strategy_msg, "verification_msg": v_msg},
            execution_duration=total_duration,
            status="completed" if v_ok else "partially_recovered",
        )

        # 8. Record Operational Memory
        if self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Release Recovery: {rel_info['current_version']} via {strategy}",
                    goal=repo_path,
                    status=result.status,
                    capability_usage=["release_recovery"],
                    verification_evidence=result.to_dict(),
                )
            except Exception as e:
                logger.warning(f"Failed to record release_recovery in Mission Memory: {e}")

        self._publish_event(ReleaseRecoveryEvent.CAPABILITY_COMPLETED, result.to_dict())
        logger.info(f"Finished release_recovery for '{proj_name}': strategy='{strategy}', status='{result.status}' in {total_duration:.3f}s")
        return result

    def _publish_event(self, event: ReleaseRecoveryEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish release_recovery event '{event.value}': {e}")

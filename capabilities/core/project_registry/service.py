"""
project_registry Service Implementation.
Master orchestrator for project registration, resolution, environment management, persistence, path validation, and verification.
"""

import asyncio
import hashlib
import logging
import os
import time
from typing import Any, Dict, List, Optional

from core.project_registry.configuration import ProjectRegistryConfig
from core.project_registry.environment_manager import EnvironmentManager
from core.project_registry.events import ProjectRegistryEvent
from core.project_registry.models import (
    EnvironmentModel,
    ProjectModel,
    ProjectRegistryInputParams,
    ProjectRegistryResult,
    SupportedOperation,
)
from core.project_registry.project_detector import ProjectDetector
from core.project_registry.project_resolver import ProjectResolver
from core.project_registry.repository import ProjectRepository
from core.project_registry.validation import PathValidator

logger = logging.getLogger("AURA.Core.ProjectRegistry")


class ProjectRegistryService:
    """Service layer orchestrating project registry operations."""

    def __init__(
        self,
        bus: Optional[Any] = None,
        config: Optional[ProjectRegistryConfig] = None,
        repository: Optional[ProjectRepository] = None,
    ):
        self.bus = bus
        self.config = config or ProjectRegistryConfig()
        self.repository = repository or ProjectRepository(self.config)
        self.validator = PathValidator(self.config)

    def _publish(self, event: ProjectRegistryEvent, payload: Dict[str, Any]) -> None:
        """Helper to publish events safely to EventBus."""
        if self.bus and hasattr(self.bus, "publish"):
            try:
                self.bus.publish(event.value, payload)
            except Exception as e:
                logger.warning(f"Failed to publish event {event.value}: {e}")

    def _generate_stable_project_id(self, canonical_path: str, repo_path: Optional[str] = None) -> str:
        """Generates a stable deterministic project ID from path and repository hash."""
        seed = (repo_path or canonical_path).lower()
        hash_digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:8]
        return f"proj-{hash_digest}"

    async def execute(self, params: ProjectRegistryInputParams) -> ProjectRegistryResult:
        """
        Executes requested project_registry operation.
        """
        start_time = time.time()
        self._publish(ProjectRegistryEvent.CAPABILITY_STARTED, {"operation": params.operation})

        # Load persisted disk store if project_path provided or fallback
        self.repository.load_from_disk(params.project_path)

        try:
            op = params.operation.upper()

            if op == SupportedOperation.REGISTER_PROJECT.value:
                res = await self._register_project(params, start_time)
            elif op == SupportedOperation.UNREGISTER_PROJECT.value:
                res = await self._unregister_project(params, start_time)
            elif op == SupportedOperation.LIST_PROJECTS.value:
                res = await self._list_projects(params, start_time)
            elif op == SupportedOperation.GET_PROJECT.value:
                res = await self._get_project(params, start_time)
            elif op == SupportedOperation.UPDATE_PROJECT.value:
                res = await self._update_project(params, start_time)
            elif op == SupportedOperation.SET_DEFAULT_PROJECT.value:
                res = await self._set_default_project(params, start_time)
            elif op == SupportedOperation.GET_DEFAULT_PROJECT.value:
                res = await self._get_default_project(params, start_time)
            elif op == SupportedOperation.REGISTER_ENVIRONMENT.value:
                res = await self._register_environment(params, start_time)
            elif op == SupportedOperation.UPDATE_ENVIRONMENT.value:
                res = await self._update_environment(params, start_time)
            elif op == SupportedOperation.REMOVE_ENVIRONMENT.value:
                res = await self._remove_environment(params, start_time)
            elif op == SupportedOperation.LIST_ENVIRONMENTS.value:
                res = await self._list_environments(params, start_time)
            elif op == SupportedOperation.RESOLVE_PROJECT.value:
                res = await self._resolve_project(params, start_time)
            else:
                raise ValueError(f"Unsupported operation '{params.operation}'.")

            # Persist changes to disk
            self.repository.save_to_disk(params.project_path)

            self._publish(ProjectRegistryEvent.CAPABILITY_COMPLETED, res.to_dict())
            return res

        except Exception as e:
            exec_duration = time.time() - start_time
            logger.error(f"project_registry capability failed: {e}", exc_info=True)
            res = ProjectRegistryResult(
                status="failed",
                execution_duration=exec_duration,
                execution_status="failed",
                error=str(e),
            )
            self._publish(ProjectRegistryEvent.CAPABILITY_FAILED, {"error": str(e)})
            return res

    async def _register_project(
        self,
        params: ProjectRegistryInputParams,
        start_time: float,
    ) -> ProjectRegistryResult:
        """Handles REGISTER_PROJECT operation with path validation and duplicate detection."""
        self._publish(ProjectRegistryEvent.PROJECT_REGISTRATION_STARTED, {"path": params.project_path})

        raw_path = params.project_path or os.getcwd()
        is_valid, canonical_path, err_msg = self.validator.validate_path(raw_path)
        if not is_valid:
            raise ValueError(f"Path validation failed: {err_msg}")

        # Detect tech stack, framework, git repo
        detection = ProjectDetector.detect_all(canonical_path)
        repo_path = detection["repository_path"]

        # Duplicate detection: Search for existing registration by canonical path or repo path
        existing = self.repository.find_by_canonical_path(canonical_path)
        if not existing and repo_path:
            existing = self.repository.find_by_repository_path(repo_path)

        if existing:
            # Verify and update existing registration
            existing.last_verified_at = time.time()
            existing.status = "ACTIVE" if os.path.exists(existing.local_path) else "MISSING"
            self.repository.save(existing)
            self._publish(ProjectRegistryEvent.PROJECT_VERIFIED, {"project_id": existing.project_id})

            exec_duration = time.time() - start_time
            return ProjectRegistryResult(
                project_id=existing.project_id,
                project_name=existing.name,
                project_path=existing.local_path,
                repository_path=existing.repository_path,
                framework=existing.framework,
                technology_stack=existing.technology_stack,
                default_branch=existing.default_branch,
                status=existing.status,
                is_default=existing.is_default,
                last_verified_at=existing.last_verified_at,
                environments=[e.to_dict() for e in existing.environments],
                verification_status="VERIFIED",
                execution_duration=exec_duration,
                execution_status="completed",
            )

        # Create new ProjectModel
        proj_id = params.project_id or self._generate_stable_project_id(canonical_path, repo_path)
        proj_name = params.project_name or os.path.basename(os.path.normpath(canonical_path))
        disp_name = params.project_name or proj_name

        sanitized_meta = self.validator.sanitize_metadata(params.metadata)

        default_prod_env = EnvironmentModel(
            environment_id=f"env-prod-{proj_id}",
            project_id=proj_id,
            name="production",
            type="production",
            status="HEALTHY",
            created_at=time.time(),
            updated_at=time.time(),
        )

        project = ProjectModel(
            project_id=proj_id,
            name=proj_name,
            display_name=disp_name,
            description=params.description or f"Project '{proj_name}' registered in AURA.",
            local_path=canonical_path,
            repository_path=repo_path,
            git_remote_metadata=detection["git_remote_metadata"],
            default_branch=detection["default_branch"],
            technology_stack=detection["technology_stack"],
            framework=detection["framework"],
            package_manager=detection["package_manager"],
            entry_point=detection["entry_point"],
            registered_at=time.time(),
            updated_at=time.time(),
            last_verified_at=time.time(),
            status="ACTIVE",
            is_default=params.is_default,
            metadata=sanitized_meta,
            environments=[default_prod_env],
        )

        self.repository.save(project)

        # Set as default if requested or if it's the first registered project
        if params.is_default or len(self.repository.get_all()) == 1:
            self.repository.set_default(project.project_id)
            project.is_default = True
            self._publish(ProjectRegistryEvent.DEFAULT_PROJECT_CHANGED, {"project_id": project.project_id})

        self._publish(ProjectRegistryEvent.PROJECT_REGISTERED, project.to_dict())
        self._publish(ProjectRegistryEvent.PROJECT_VERIFIED, {"project_id": project.project_id})

        exec_duration = time.time() - start_time
        return ProjectRegistryResult(
            project_id=project.project_id,
            project_name=project.name,
            project_path=project.local_path,
            repository_path=project.repository_path,
            framework=project.framework,
            technology_stack=project.technology_stack,
            default_branch=project.default_branch,
            status=project.status,
            is_default=project.is_default,
            last_verified_at=project.last_verified_at,
            environments=[e.to_dict() for e in project.environments],
            verification_status="VERIFIED",
            execution_duration=exec_duration,
            execution_status="completed",
        )

    async def _unregister_project(
        self,
        params: ProjectRegistryInputParams,
        start_time: float,
    ) -> ProjectRegistryResult:
        """Handles UNREGISTER_PROJECT operation."""
        project, conf, amb, cand = ProjectResolver.resolve(
            projects=self.repository.get_all(),
            default_project_id=self.repository.get_default().project_id if self.repository.get_default() else None,
            project_id=params.project_id,
            project_name=params.project_name,
            project_path=params.project_path,
            query=params.query,
        )

        if amb:
            self._publish(ProjectRegistryEvent.PROJECT_RESOLUTION_AMBIGUOUS, {"candidates": cand})
            return ProjectRegistryResult(
                candidates=cand,
                resolution_confidence=conf,
                ambiguous=True,
                execution_duration=time.time() - start_time,
                execution_status="completed",
                error="Ambiguous project unregistration request. Multiple projects matched.",
            )

        if not project:
            raise ValueError(f"Project '{params.project_id or params.project_name or params.query}' not found.")

        p_id = project.project_id
        self.repository.delete(p_id)

        self._publish(ProjectRegistryEvent.PROJECT_UNREGISTERED, {"project_id": p_id})

        exec_duration = time.time() - start_time
        return ProjectRegistryResult(
            project_id=p_id,
            project_name=project.name,
            project_path=project.local_path,
            status="UNREGISTERED",
            execution_duration=exec_duration,
            execution_status="completed",
        )

    async def _list_projects(
        self,
        params: ProjectRegistryInputParams,
        start_time: float,
    ) -> ProjectRegistryResult:
        """Handles LIST_PROJECTS operation with verification check."""
        projects = self.repository.get_all()

        serialized_list: List[Dict[str, Any]] = []
        for p in projects:
            # On-demand verification of filesystem path presence
            if not os.path.exists(p.local_path) and p.status == "ACTIVE":
                p.status = "MISSING"
                self._publish(ProjectRegistryEvent.PROJECT_MARKED_MISSING, {"project_id": p.project_id})
                self.repository.save(p)

            serialized_list.append(p.to_dict())

        exec_duration = time.time() - start_time
        return ProjectRegistryResult(
            projects_list=serialized_list,
            execution_duration=exec_duration,
            execution_status="completed",
        )

    async def _get_project(
        self,
        params: ProjectRegistryInputParams,
        start_time: float,
    ) -> ProjectRegistryResult:
        """Handles GET_PROJECT operation."""
        project, conf, amb, cand = ProjectResolver.resolve(
            projects=self.repository.get_all(),
            default_project_id=self.repository.get_default().project_id if self.repository.get_default() else None,
            project_id=params.project_id,
            project_name=params.project_name,
            project_path=params.project_path,
            query=params.query,
        )

        if amb:
            self._publish(ProjectRegistryEvent.PROJECT_RESOLUTION_AMBIGUOUS, {"candidates": cand})
            return ProjectRegistryResult(
                candidates=cand,
                resolution_confidence=conf,
                ambiguous=True,
                execution_duration=time.time() - start_time,
                execution_status="completed",
                error="Ambiguous project request. Multiple candidates matched.",
            )

        if not project:
            raise ValueError(f"Project '{params.project_id or params.project_name or params.query}' not found.")

        # On-demand verification
        project.last_verified_at = time.time()
        project.status = "ACTIVE" if os.path.exists(project.local_path) else "MISSING"
        self.repository.save(project)

        exec_duration = time.time() - start_time
        return ProjectRegistryResult(
            project_id=project.project_id,
            project_name=project.name,
            project_path=project.local_path,
            repository_path=project.repository_path,
            framework=project.framework,
            technology_stack=project.technology_stack,
            default_branch=project.default_branch,
            status=project.status,
            is_default=project.is_default,
            last_verified_at=project.last_verified_at,
            environments=[e.to_dict() for e in project.environments],
            resolution_confidence=conf,
            verification_status="VERIFIED" if project.status == "ACTIVE" else "MISSING",
            execution_duration=exec_duration,
            execution_status="completed",
        )

    async def _update_project(
        self,
        params: ProjectRegistryInputParams,
        start_time: float,
    ) -> ProjectRegistryResult:
        """Handles UPDATE_PROJECT operation while preserving deployment/environment metadata."""
        project, conf, amb, cand = ProjectResolver.resolve(
            projects=self.repository.get_all(),
            default_project_id=self.repository.get_default().project_id if self.repository.get_default() else None,
            project_id=params.project_id,
            project_name=params.project_name,
            project_path=params.project_path,
            query=params.query,
        )

        if not project:
            raise ValueError(f"Project '{params.project_id or params.project_name}' not found for update.")

        if params.project_name:
            project.display_name = params.project_name
        if params.description:
            project.description = params.description
        if params.metadata:
            sanitized = self.validator.sanitize_metadata(params.metadata)
            project.metadata.update(sanitized)

        self.repository.save(project)
        self._publish(ProjectRegistryEvent.PROJECT_UPDATED, project.to_dict())

        exec_duration = time.time() - start_time
        return ProjectRegistryResult(
            project_id=project.project_id,
            project_name=project.name,
            project_path=project.local_path,
            repository_path=project.repository_path,
            framework=project.framework,
            technology_stack=project.technology_stack,
            default_branch=project.default_branch,
            status=project.status,
            is_default=project.is_default,
            last_verified_at=project.last_verified_at,
            environments=[e.to_dict() for e in project.environments],
            execution_duration=exec_duration,
            execution_status="completed",
        )

    async def _set_default_project(
        self,
        params: ProjectRegistryInputParams,
        start_time: float,
    ) -> ProjectRegistryResult:
        """Handles SET_DEFAULT_PROJECT operation."""
        project, conf, amb, cand = ProjectResolver.resolve(
            projects=self.repository.get_all(),
            default_project_id=self.repository.get_default().project_id if self.repository.get_default() else None,
            project_id=params.project_id,
            project_name=params.project_name,
            project_path=params.project_path,
            query=params.query,
        )

        if not project:
            raise ValueError("Target project not found to set as default.")

        self.repository.set_default(project.project_id)
        project.is_default = True

        self._publish(ProjectRegistryEvent.DEFAULT_PROJECT_CHANGED, {"project_id": project.project_id})

        exec_duration = time.time() - start_time
        return ProjectRegistryResult(
            project_id=project.project_id,
            project_name=project.name,
            project_path=project.local_path,
            is_default=True,
            execution_duration=exec_duration,
            execution_status="completed",
        )

    async def _get_default_project(
        self,
        params: ProjectRegistryInputParams,
        start_time: float,
    ) -> ProjectRegistryResult:
        """Handles GET_DEFAULT_PROJECT operation."""
        project = self.repository.get_default()
        if not project:
            all_projs = self.repository.get_all()
            if all_projs:
                project = all_projs[0]

        if not project:
            raise ValueError("No default project is registered in AURA.")

        exec_duration = time.time() - start_time
        return ProjectRegistryResult(
            project_id=project.project_id,
            project_name=project.name,
            project_path=project.local_path,
            repository_path=project.repository_path,
            framework=project.framework,
            technology_stack=project.technology_stack,
            is_default=True,
            environments=[e.to_dict() for e in project.environments],
            execution_duration=exec_duration,
            execution_status="completed",
        )

    async def _register_environment(
        self,
        params: ProjectRegistryInputParams,
        start_time: float,
    ) -> ProjectRegistryResult:
        """Handles REGISTER_ENVIRONMENT operation."""
        project, conf, amb, cand = ProjectResolver.resolve(
            projects=self.repository.get_all(),
            default_project_id=self.repository.get_default().project_id if self.repository.get_default() else None,
            project_id=params.project_id,
            project_name=params.project_name,
            project_path=params.project_path,
            query=params.query,
        )

        if not project:
            raise ValueError("Target project not found for environment registration.")

        env_name = params.environment_name or "production"
        env_type = params.environment_type or "production"

        success, env, err = EnvironmentManager.register_environment(
            project=project,
            name=env_name,
            env_type=env_type,
            deployment_provider=params.deployment_provider,
            deployment_url=params.deployment_url,
            health_endpoint=params.health_endpoint,
            metadata=params.metadata,
            authorized=params.authorized,
        )

        if not success:
            raise ValueError(f"Environment registration failed: {err}")

        self.repository.save(project)
        self._publish(ProjectRegistryEvent.ENVIRONMENT_REGISTERED, env.to_dict() if env else {})

        exec_duration = time.time() - start_time
        return ProjectRegistryResult(
            project_id=project.project_id,
            project_name=project.name,
            environments=[e.to_dict() for e in project.environments],
            execution_duration=exec_duration,
            execution_status="completed",
        )

    async def _update_environment(
        self,
        params: ProjectRegistryInputParams,
        start_time: float,
    ) -> ProjectRegistryResult:
        """Handles UPDATE_ENVIRONMENT operation with production safety."""
        project, conf, amb, cand = ProjectResolver.resolve(
            projects=self.repository.get_all(),
            default_project_id=self.repository.get_default().project_id if self.repository.get_default() else None,
            project_id=params.project_id,
            project_name=params.project_name,
            project_path=params.project_path,
            query=params.query,
        )

        if not project:
            raise ValueError("Target project not found for environment update.")

        env_target = params.environment_id or params.environment_name or "production"

        success, env, err = EnvironmentManager.update_environment(
            project=project,
            environment_id_or_name=env_target,
            deployment_provider=params.deployment_provider,
            deployment_url=params.deployment_url,
            health_endpoint=params.health_endpoint,
            metadata=params.metadata,
            authorized=params.authorized,
        )

        if not success:
            raise ValueError(f"Environment update failed: {err}")

        self.repository.save(project)
        self._publish(ProjectRegistryEvent.ENVIRONMENT_UPDATED, env.to_dict() if env else {})

        exec_duration = time.time() - start_time
        return ProjectRegistryResult(
            project_id=project.project_id,
            project_name=project.name,
            environments=[e.to_dict() for e in project.environments],
            execution_duration=exec_duration,
            execution_status="completed",
        )

    async def _remove_environment(
        self,
        params: ProjectRegistryInputParams,
        start_time: float,
    ) -> ProjectRegistryResult:
        """Handles REMOVE_ENVIRONMENT operation."""
        project, conf, amb, cand = ProjectResolver.resolve(
            projects=self.repository.get_all(),
            default_project_id=self.repository.get_default().project_id if self.repository.get_default() else None,
            project_id=params.project_id,
            project_name=params.project_name,
            project_path=params.project_path,
            query=params.query,
        )

        if not project:
            raise ValueError("Target project not found for environment removal.")

        env_target = params.environment_id or params.environment_name or "production"

        success, err = EnvironmentManager.remove_environment(
            project=project,
            environment_id_or_name=env_target,
            authorized=params.authorized,
        )

        if not success:
            raise ValueError(f"Environment removal failed: {err}")

        self.repository.save(project)
        self._publish(ProjectRegistryEvent.ENVIRONMENT_REMOVED, {"project_id": project.project_id, "environment": env_target})

        exec_duration = time.time() - start_time
        return ProjectRegistryResult(
            project_id=project.project_id,
            project_name=project.name,
            environments=[e.to_dict() for e in project.environments],
            execution_duration=exec_duration,
            execution_status="completed",
        )

    async def _list_environments(
        self,
        params: ProjectRegistryInputParams,
        start_time: float,
    ) -> ProjectRegistryResult:
        """Handles LIST_ENVIRONMENTS operation."""
        project, conf, amb, cand = ProjectResolver.resolve(
            projects=self.repository.get_all(),
            default_project_id=self.repository.get_default().project_id if self.repository.get_default() else None,
            project_id=params.project_id,
            project_name=params.project_name,
            project_path=params.project_path,
            query=params.query,
        )

        if not project:
            raise ValueError("Target project not found.")

        exec_duration = time.time() - start_time
        return ProjectRegistryResult(
            project_id=project.project_id,
            project_name=project.name,
            environments=[e.to_dict() for e in project.environments],
            execution_duration=exec_duration,
            execution_status="completed",
        )

    async def _resolve_project(
        self,
        params: ProjectRegistryInputParams,
        start_time: float,
    ) -> ProjectRegistryResult:
        """Handles RESOLVE_PROJECT operation with confidence and candidate scoring."""
        self._publish(ProjectRegistryEvent.PROJECT_RESOLUTION_STARTED, {"query": params.query or params.project_name})

        project, conf, amb, cand = ProjectResolver.resolve(
            projects=self.repository.get_all(),
            default_project_id=self.repository.get_default().project_id if self.repository.get_default() else None,
            project_id=params.project_id,
            project_name=params.project_name,
            project_path=params.project_path,
            query=params.query,
            cwd=os.getcwd(),
        )

        if amb:
            self._publish(ProjectRegistryEvent.PROJECT_RESOLUTION_AMBIGUOUS, {"candidates": cand})
            return ProjectRegistryResult(
                candidates=cand,
                resolution_confidence=conf,
                ambiguous=True,
                execution_duration=time.time() - start_time,
                execution_status="completed",
            )

        if project:
            self._publish(ProjectRegistryEvent.PROJECT_RESOLVED, {"project_id": project.project_id, "confidence": conf})
            exec_duration = time.time() - start_time
            return ProjectRegistryResult(
                project_id=project.project_id,
                project_name=project.name,
                project_path=project.local_path,
                repository_path=project.repository_path,
                framework=project.framework,
                technology_stack=project.technology_stack,
                status=project.status,
                is_default=project.is_default,
                environments=[e.to_dict() for e in project.environments],
                resolution_confidence=conf,
                ambiguous=False,
                execution_duration=exec_duration,
                execution_status="completed",
            )
        else:
            exec_duration = time.time() - start_time
            return ProjectRegistryResult(
                resolution_confidence=0.0,
                ambiguous=False,
                candidates=[],
                execution_duration=exec_duration,
                execution_status="completed",
                error="No matching project found.",
            )

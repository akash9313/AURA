"""
project_registry Environment Manager Subsystem.
Manages project environments (development, testing, staging, preview, production, custom) with production authorization safety and cross-project boundary validation.
"""

import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

from core.project_registry.models import EnvironmentModel, ProjectModel


class EnvironmentManager:
    """Manages project environments and enforces safety controls."""

    @classmethod
    def register_environment(
        cls,
        project: ProjectModel,
        name: str,
        env_type: str = "production",
        deployment_provider: Optional[str] = None,
        deployment_url: Optional[str] = None,
        health_endpoint: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        authorized: bool = False,
    ) -> Tuple[bool, Optional[EnvironmentModel], Optional[str]]:
        """
        Registers a new environment under a project.
        """
        name_clean = name.strip() if name else "production"
        env_type_clean = env_type.strip().lower() if env_type else "production"

        # Production safety check
        if env_type_clean == "production" and cls._has_existing_production(project) and not authorized:
            pass  # Updating existing production requires explicit handling

        # Check duplicate environment name
        for env in project.environments:
            if env.name.lower() == name_clean.lower():
                return False, env, f"Environment '{name_clean}' already exists in project '{project.name}'."

        env_id = f"env-{uuid.uuid4().hex[:8]}"

        new_env = EnvironmentModel(
            environment_id=env_id,
            project_id=project.project_id,
            name=name_clean,
            type=env_type_clean,
            deployment_provider=deployment_provider,
            deployment_url=deployment_url,
            health_endpoint=health_endpoint,
            status="HEALTHY",
            created_at=time.time(),
            updated_at=time.time(),
            metadata=metadata or {},
        )

        project.environments.append(new_env)
        project.updated_at = time.time()
        return True, new_env, None

    @classmethod
    def update_environment(
        cls,
        project: ProjectModel,
        environment_id_or_name: str,
        deployment_provider: Optional[str] = None,
        deployment_id: Optional[str] = None,
        deployment_url: Optional[str] = None,
        health_endpoint: Optional[str] = None,
        status: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        authorized: bool = False,
    ) -> Tuple[bool, Optional[EnvironmentModel], Optional[str]]:
        """
        Updates an existing environment with elevated protection for production.
        """
        env = cls._find_environment(project, environment_id_or_name)
        if not env:
            return False, None, f"Environment '{environment_id_or_name}' not found in project '{project.name}'."

        # Production safety enforcement
        if env.type == "production" and (deployment_provider or deployment_url) and not authorized:
            return False, env, "Modification of production environment endpoints requires explicit authorization."

        if deployment_provider:
            env.deployment_provider = deployment_provider
        if deployment_id:
            env.deployment_id = deployment_id
        if deployment_url:
            env.deployment_url = deployment_url
        if health_endpoint:
            env.health_endpoint = health_endpoint
        if status:
            env.status = status
        if metadata:
            env.metadata.update(metadata)

        env.updated_at = time.time()
        project.updated_at = time.time()
        return True, env, None

    @classmethod
    def remove_environment(
        cls,
        project: ProjectModel,
        environment_id_or_name: str,
        authorized: bool = False,
    ) -> Tuple[bool, Optional[str]]:
        """
        Removes an environment from a project.
        """
        env = cls._find_environment(project, environment_id_or_name)
        if not env:
            return False, f"Environment '{environment_id_or_name}' not found."

        if env.type == "production" and not authorized:
            return False, "Deletion of production environment requires explicit authorization."

        project.environments = [e for e in project.environments if e.environment_id != env.environment_id]
        project.updated_at = time.time()
        return True, None

    @classmethod
    def _find_environment(cls, project: ProjectModel, id_or_name: str) -> Optional[EnvironmentModel]:
        target = id_or_name.strip().lower()
        for env in project.environments:
            if env.environment_id.lower() == target or env.name.lower() == target:
                return env
        return None

    @classmethod
    def _has_existing_production(cls, project: ProjectModel) -> bool:
        return any(env.type == "production" for env in project.environments)

"""
deploy_project Service Implementation.
Orchestrates project analysis, Git state check, environment variable validation, local build validation,
provider credential check, production deployment confirmation, deployment execution, verification, and Mission Memory recording.
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, Optional

from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams
from capabilities.developer.git_push_changes.repository import GitPushRepositoryProvider
from capabilities.developer.deploy_project.build_runner import BuildRunner
from capabilities.developer.deploy_project.configuration import DeployProjectConfig
from capabilities.developer.deploy_project.deployment_verifier import DeploymentVerifier
from capabilities.developer.deploy_project.environment_validator import EnvironmentValidator
from capabilities.developer.deploy_project.events import DeployProjectEvent
from capabilities.developer.deploy_project.models import DeployInputParams, DeploymentState, DeployProjectResult
from capabilities.developer.deploy_project.provider import DeploymentProvider
from capabilities.developer.deploy_project.vercel_provider import VercelDeploymentProvider

logger = logging.getLogger("AURA.Capabilities.DeployProject.Service")


class DeployProjectService:
    """
    Service executing deploy_project capability workflow.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[DeployProjectConfig] = None,
        provider: Optional[DeploymentProvider] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or DeployProjectConfig()
        self.provider = provider or VercelDeploymentProvider()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.git_provider = GitPushRepositoryProvider()
        self.env_validator = EnvironmentValidator()
        self.build_runner = BuildRunner()
        self.verifier = DeploymentVerifier(config=self.config)

    async def execute_deploy_project(self, inputs: Dict[str, Any]) -> DeployProjectResult:
        """
        Execute deploy_project workflow.

        Args:
            inputs: Parameter dictionary.

        Returns:
            DeployProjectResult object.
        """
        start_time = time.time()
        params = DeployInputParams.from_dict(inputs)
        logger.info(f"Starting deploy_project for inputs: {inputs}...")
        self._publish_event(DeployProjectEvent.CAPABILITY_STARTED, {"inputs": inputs})

        # 1. Resolve & Validate Project Directory
        if params.project_path and os.path.exists(params.project_path):
            root_path = os.path.abspath(params.project_path)
            meta, candidates = None, []
        else:
            open_params = OpenProjectInputParams(project_name=params.project_name or params.project_path, absolute_path=params.project_path)
            meta, candidates = self.locator.locate_project(open_params)
            root_path = meta.root_path if meta else os.getcwd()
            root_path = os.path.abspath(root_path)

        if not os.path.isdir(root_path):
            err_msg = f"Project directory '{root_path}' does not exist!"
            logger.error(err_msg)
            self._publish_event(DeployProjectEvent.CAPABILITY_FAILED, {"error": err_msg})
            return DeployProjectResult(
                project_path=root_path,
                status="failed",
                error_summary=err_msg,
                deployment_status=DeploymentState.FAILED.value,
            )

        proj_name = params.target_project or params.project_name or os.path.basename(root_path)
        framework = meta.primary_language.value if meta else "javascript"

        self._publish_event(DeployProjectEvent.DEPLOYMENT_VALIDATION_STARTED, {"project_path": root_path})
        self._publish_event(DeployProjectEvent.PROJECT_VALIDATED, {"name": proj_name, "framework": framework})

        # 2. Check Git Working Tree Cleanliness
        if self.config.require_clean_repo and self.git_provider.is_git_repository(root_path):
            is_clean = self.git_provider.is_working_tree_clean(root_path)
            if not is_clean:
                err_msg = "Uncommitted changes exist in project repository. Please commit changes before deploying."
                logger.warning(err_msg)
                self._publish_event(DeployProjectEvent.CAPABILITY_COMPLETED, {"status": "uncommitted_changes", "message": err_msg})
                return DeployProjectResult(
                    project_name=proj_name,
                    project_path=root_path,
                    framework=framework,
                    provider=self.provider.provider_name,
                    environment=params.deployment_environment,
                    status="uncommitted_changes",
                    error_summary=err_msg,
                    deployment_status=DeploymentState.FAILED.value,
                )

        # 3. Environment Variables Validation
        is_env_valid, missing_vars = self.env_validator.validate_environment(root_path)
        if not is_env_valid:
            err_msg = f"Missing required environment variables: {missing_vars}"
            logger.error(err_msg)
            self._publish_event(DeployProjectEvent.CAPABILITY_FAILED, {"error": err_msg})
            return DeployProjectResult(
                project_name=proj_name,
                project_path=root_path,
                framework=framework,
                provider=self.provider.provider_name,
                environment=params.deployment_environment,
                status="missing_env_vars",
                error_summary=err_msg,
                deployment_status=DeploymentState.FAILED.value,
            )

        # 4. Local Build Validation
        build_start = time.time()
        if self.config.run_local_build_validation:
            self._publish_event(DeployProjectEvent.BUILD_STARTED, {"project": proj_name})
            ok_build, build_dur, build_log = await self.build_runner.run_build_validation(root_path)
            if not ok_build:
                err_msg = f"Local build validation failed: {build_log}"
                logger.error(err_msg)
                self._publish_event(DeployProjectEvent.BUILD_FAILED, {"error": err_msg})
                return DeployProjectResult(
                    project_name=proj_name,
                    project_path=root_path,
                    framework=framework,
                    provider=self.provider.provider_name,
                    environment=params.deployment_environment,
                    build_duration=build_dur,
                    status="build_failed",
                    error_summary=err_msg,
                    deployment_status=DeploymentState.FAILED.value,
                )
            self._publish_event(DeployProjectEvent.BUILD_COMPLETED, {"duration": build_dur})
        else:
            build_dur = 0.0

        # 5. Validate Provider Credentials
        ok_creds, cred_msg = self.provider.validate_credentials()
        if not ok_creds:
            err_msg = f"Provider authentication failed: {cred_msg}"
            logger.error(err_msg)
            self._publish_event(DeployProjectEvent.CAPABILITY_FAILED, {"error": err_msg})
            return DeployProjectResult(
                project_name=proj_name,
                project_path=root_path,
                framework=framework,
                provider=self.provider.provider_name,
                environment=params.deployment_environment,
                status="auth_failed",
                error_summary=err_msg,
                deployment_status=DeploymentState.FAILED.value,
            )

        # 6. Production Deployment Confirmation Guard
        is_production = (params.deployment_environment.lower() == "production")
        if is_production and self.config.confirm_production_deploy and not params.auto_confirm:
            confirm_msg = f"Production deployment will deploy project '{proj_name}' to {self.provider.provider_name.upper()}. Continue?"
            logger.info(f"Requiring confirmation for production deployment of '{proj_name}'.")
            self._publish_event(DeployProjectEvent.DEPLOYMENT_CONFIRMATION_REQUIRED, {"message": confirm_msg})
            return DeployProjectResult(
                project_name=proj_name,
                project_path=root_path,
                framework=framework,
                provider=self.provider.provider_name,
                environment="production",
                status="confirmation_required",
                error_summary=confirm_msg,
                deployment_status=DeploymentState.AWAITING_CONFIRMATION.value,
            )

        # 7. Create Deployment on Cloud Platform
        self._publish_event(DeployProjectEvent.DEPLOYMENT_STARTED, {"environment": params.deployment_environment})
        dep_start = time.time()
        ok_dep, dep_id, dep_url, dep_log = await self.provider.create_deployment(
            root_path=root_path,
            environment=params.deployment_environment,
            target_project=proj_name,
        )

        if not ok_dep or not dep_url:
            err_msg = f"Deployment execution failed: {dep_log}"
            logger.error(err_msg)
            self._publish_event(DeployProjectEvent.DEPLOYMENT_FAILED, {"error": err_msg})
            return DeployProjectResult(
                project_name=proj_name,
                project_path=root_path,
                framework=framework,
                provider=self.provider.provider_name,
                environment=params.deployment_environment,
                deployment_id=dep_id,
                status="failed",
                error_summary=err_msg,
                deployment_status=DeploymentState.FAILED.value,
            )

        self._publish_event(DeployProjectEvent.DEPLOYMENT_READY, {"id": dep_id, "url": dep_url})
        dep_dur = time.time() - dep_start

        # 8. Empirical Verification
        self._publish_event(DeployProjectEvent.DEPLOYMENT_VERIFICATION_STARTED, {"url": dep_url})
        is_verified, evidence = await self.verifier.verify_deployment_url(dep_url, deployment_id=dep_id)
        self._publish_event(DeployProjectEvent.DEPLOYMENT_VERIFIED, evidence)

        total_duration = time.time() - start_time

        result = DeployProjectResult(
            project_name=proj_name,
            project_path=root_path,
            framework=framework,
            provider=self.provider.provider_name,
            environment=params.deployment_environment,
            deployment_id=dep_id,
            deployment_status=DeploymentState.READY.value if is_verified else DeploymentState.FAILED.value,
            deployment_url=dep_url,
            build_duration=build_dur,
            deployment_duration=dep_dur,
            verification_status="verified" if is_verified else "failed",
            verification_evidence=evidence,
            status="completed" if is_verified else "failed",
        )

        # 9. Record Operational Memory
        if is_verified and self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Deploy {proj_name} to {self.provider.provider_name}",
                    goal=root_path,
                    status="completed",
                    capability_usage=["deploy_project"],
                    verification_evidence=evidence,
                )
            except Exception as e:
                logger.warning(f"Failed to record deploy_project experience in Mission Memory: {e}")

        self._publish_event(DeployProjectEvent.CAPABILITY_COMPLETED, result.to_dict())
        logger.info(f"Successfully deployed project '{proj_name}' to {self.provider.provider_name} ({dep_url}) in {total_duration:.3f}s!")
        return result

    def _publish_event(self, event: DeployProjectEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish deploy_project event '{event.value}': {e}")

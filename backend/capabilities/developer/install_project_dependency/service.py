"""
install_project_dependency Service Implementation.
Orchestrates project analysis, lockfile package manager detection, command building, non-blocking async execution, empirical verification, and Mission Memory recording.
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, Optional

from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams
from capabilities.developer.install_project_dependency.command_builder import CommandBuilder, UnsafePackageNameError
from capabilities.developer.install_project_dependency.configuration import InstallDependencyConfig
from capabilities.developer.install_project_dependency.dependency_resolver import DependencyResolver
from capabilities.developer.install_project_dependency.events import InstallDependencyEvent
from capabilities.developer.install_project_dependency.models import (
    DependencyInstallState,
    InstallDependencyInputParams,
    InstallDependencyResult,
)
from capabilities.developer.install_project_dependency.package_manager import PackageManagerDetector
from capabilities.developer.install_project_dependency.process_manager import InstallProcessManager
from capabilities.developer.install_project_dependency.verifier import DependencyVerifier

logger = logging.getLogger("AURA.Capabilities.InstallDependency.Service")


class InstallDependencyService:
    """
    Service executing install_project_dependency capability workflow.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[InstallDependencyConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or InstallDependencyConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.pm_detector = PackageManagerDetector()
        self.resolver = DependencyResolver()
        self.builder = CommandBuilder(config=self.config)
        self.proc_manager = InstallProcessManager()
        self.verifier = DependencyVerifier()

    async def execute_install_dependency(self, inputs: Dict[str, Any]) -> InstallDependencyResult:
        """
        Execute install_project_dependency workflow.

        Args:
            inputs: Parameter dictionary.

        Returns:
            InstallDependencyResult object.
        """
        start_time = time.time()
        params = InstallDependencyInputParams.from_dict(inputs)
        logger.info(f"Starting install_project_dependency for inputs: {inputs}...")
        self._publish_event(InstallDependencyEvent.CAPABILITY_STARTED, {"inputs": inputs})

        # 1. Resolve Project Directory
        self._publish_event(InstallDependencyEvent.PROJECT_ANALYSIS_STARTED, {"inputs": inputs})
        try:
            open_params = OpenProjectInputParams(project_name=params.project_name, absolute_path=params.project_path)
            meta, candidates = self.locator.locate_project(open_params)
            if not meta and candidates:
                meta = self.locator.detector.detect_project(candidates[0].path)
        except Exception as e:
            err_msg = f"Failed to locate project directory: {e}"
            logger.error(err_msg)
            self._publish_event(InstallDependencyEvent.CAPABILITY_FAILED, {"error": err_msg})
            return InstallDependencyResult(
                package_name=params.package_name,
                status=DependencyInstallState.FAILED.value,
                error_summary=err_msg,
                installation_duration=time.time() - start_time,
            )

        root_path = meta.root_path

        # 2. Package Manager Detection
        pkg_mgr, lockfile = self.pm_detector.detect_package_manager(root_path, preferred=params.package_manager)
        self._publish_event(InstallDependencyEvent.PACKAGE_MANAGER_DETECTED, {"package_manager": pkg_mgr, "lockfile": lockfile})

        # 3. Check Existing Dependency
        self._publish_event(InstallDependencyEvent.DEPENDENCY_CHECK_STARTED, {"package_name": params.package_name})
        already_installed, curr_ver = self.resolver.check_existing_dependency(root_path, params.package_name, params.package_version)
        if already_installed and not params.package_version:
            logger.info(f"Dependency '{params.package_name}' already installed ({curr_ver}). Returning existing status.")
            already_res = InstallDependencyResult(
                project_name=meta.project_name,
                project_path=root_path,
                package_name=params.package_name,
                requested_version=params.package_version,
                installed_version=curr_ver,
                package_manager=pkg_mgr,
                dependency_type=params.dependency_type,
                status=DependencyInstallState.COMPLETED.value,
                installation_duration=time.time() - start_time,
                configuration_changed=False,
                lockfile_changed=False,
                verification_status="verified",
            )
            self._publish_event(InstallDependencyEvent.CAPABILITY_COMPLETED, already_res.to_dict())
            return already_res

        # 4. Command Generation & Safety Validation
        try:
            cmd_args = self.builder.build_command(
                package_manager=pkg_mgr,
                package_name=params.package_name,
                package_version=params.package_version,
                dependency_type=params.dependency_type,
                is_dev=params.is_dev_dependency,
            )
        except (UnsafePackageNameError, Exception) as e:
            err_msg = f"Security / Command build error: {e}"
            logger.error(err_msg)
            self._publish_event(InstallDependencyEvent.DEPENDENCY_INSTALL_FAILED, {"error": err_msg})
            return InstallDependencyResult(
                project_name=meta.project_name,
                project_path=root_path,
                package_name=params.package_name,
                package_manager=pkg_mgr,
                status=DependencyInstallState.FAILED.value,
                error_summary=err_msg,
                installation_duration=time.time() - start_time,
            )

        # 5. Execute Installation Process Asynchronously
        self._publish_event(InstallDependencyEvent.DEPENDENCY_INSTALL_STARTED, {"command": " ".join(cmd_args)})
        exit_code, stdout_txt, stderr_txt, install_duration = await self.proc_manager.execute_install_command(
            cmd_args=cmd_args,
            cwd=root_path,
            timeout_sec=self.config.install_timeout_sec,
        )

        if exit_code != 0:
            err_summary = f"Installation command failed with exit code {exit_code}: {stderr_txt[-200:] if stderr_txt else stdout_txt[-200:]}"
            self._publish_event(InstallDependencyEvent.DEPENDENCY_INSTALL_FAILED, {"error": err_summary})
            return InstallDependencyResult(
                project_name=meta.project_name,
                project_path=root_path,
                package_name=params.package_name,
                package_manager=pkg_mgr,
                command_type=" ".join(cmd_args),
                status=DependencyInstallState.FAILED.value,
                installation_duration=install_duration,
                error_summary=err_summary,
            )

        # 6. Empirical Verification
        self._publish_event(InstallDependencyEvent.DEPENDENCY_VERIFICATION_STARTED, {"package_name": params.package_name})
        is_verified, evidence = await self.verifier.verify_installation(
            root_path=root_path,
            package_name=params.package_name,
            package_manager=pkg_mgr,
            lockfile_name=lockfile,
        )

        final_status = DependencyInstallState.COMPLETED.value if is_verified else DependencyInstallState.FAILED.value
        self._publish_event(InstallDependencyEvent.DEPENDENCY_VERIFIED, evidence)

        total_duration = time.time() - start_time

        result = InstallDependencyResult(
            project_name=meta.project_name,
            project_path=root_path,
            package_name=params.package_name,
            requested_version=params.package_version,
            installed_version=evidence.get("installed_version", params.package_version or "latest"),
            package_manager=pkg_mgr,
            dependency_type=params.dependency_type,
            command_type=" ".join(cmd_args),
            status=final_status,
            installation_duration=install_duration,
            configuration_changed=evidence.get("config_updated", False),
            lockfile_changed=evidence.get("lockfile_updated", False),
            verification_status="verified" if is_verified else "failed",
            verification_evidence=evidence,
            error_summary=None if is_verified else "Verification failed to confirm dependency entry in configuration",
        )

        # 7. Record Operational Memory
        if is_verified and self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Install {params.package_name} in {meta.project_name}",
                    goal=root_path,
                    status="completed",
                    capability_usage=["install_project_dependency"],
                    verification_evidence=evidence,
                )
            except Exception as e:
                logger.warning(f"Failed to record install_project_dependency experience in Mission Memory: {e}")

        self._publish_event(InstallDependencyEvent.CAPABILITY_COMPLETED, result.to_dict())
        logger.info(f"Successfully installed '{params.package_name}' in '{meta.project_name}' in {total_duration:.3f}s!")
        return result

    def _publish_event(self, event: InstallDependencyEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish install_project_dependency event '{event.value}': {e}")

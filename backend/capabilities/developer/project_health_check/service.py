"""
project_health_check Service Implementation.
Orchestrates read-only project analysis, dependency checking, configuration checking,
environment variable checking, Git status checking, test checking, build checking, security scanning,
weighted health scoring, deployment readiness evaluation, empirical verification, and Mission Memory recording.
Strictly READ-ONLY with respect to repository source code and system configuration!
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, Optional

from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams
from capabilities.developer.project_health_check.build_checker import BuildChecker
from capabilities.developer.project_health_check.configuration import HealthCheckConfig
from capabilities.developer.project_health_check.configuration_checker import ConfigurationChecker
from capabilities.developer.project_health_check.dependency_checker import DependencyChecker
from capabilities.developer.project_health_check.environment_checker import EnvironmentChecker
from capabilities.developer.project_health_check.events import HealthCheckEvent
from capabilities.developer.project_health_check.git_checker import GitChecker
from capabilities.developer.project_health_check.health_scorer import HealthScorer
from capabilities.developer.project_health_check.models import HealthCheckInputParams, HealthFinding, ProjectHealthResult
from capabilities.developer.project_health_check.project_analyzer import HealthProjectAnalyzer
from capabilities.developer.project_health_check.security_checker import HealthSecurityChecker
from capabilities.developer.project_health_check.test_checker import TestChecker
from capabilities.developer.project_health_check.verifier import HealthCheckVerifier

logger = logging.getLogger("AURA.Capabilities.HealthCheck.Service")


class ProjectHealthCheckService:
    """
    Service executing project_health_check capability workflow.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[HealthCheckConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or HealthCheckConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.analyzer = HealthProjectAnalyzer()
        self.dep_checker = DependencyChecker()
        self.cfg_checker = ConfigurationChecker()
        self.env_checker = EnvironmentChecker()
        self.git_checker = GitChecker()
        self.test_checker = TestChecker()
        self.build_checker = BuildChecker()
        self.sec_checker = HealthSecurityChecker()
        self.scorer = HealthScorer(config=self.config)
        self.verifier = HealthCheckVerifier()

    async def execute_health_check(self, inputs: Dict[str, Any]) -> ProjectHealthResult:
        """
        Execute read-only project_health_check workflow.

        Args:
            inputs: Parameter dictionary.

        Returns:
            ProjectHealthResult object.
        """
        start_time = time.time()
        params = HealthCheckInputParams.from_dict(inputs)
        logger.info(f"Starting project_health_check for inputs: {inputs}...")
        self._publish_event(HealthCheckEvent.CAPABILITY_STARTED, {"inputs": inputs})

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
            self._publish_event(HealthCheckEvent.CAPABILITY_FAILED, {"error": err_msg})
            return ProjectHealthResult(
                project_path=root_path,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        proj_name = os.path.basename(root_path)

        # 2. Inspect Project Type & Stack
        self._publish_event(HealthCheckEvent.PROJECT_ANALYSIS_STARTED, {"path": root_path})
        proj_info = self.analyzer.analyze_project(root_path)
        self._publish_event(HealthCheckEvent.PROJECT_ANALYZED, proj_info)

        all_findings: List[HealthFinding] = []
        all_passed: List[str] = []
        all_skipped: List[str] = []

        # 3. Dependency Check
        self._publish_event(HealthCheckEvent.DEPENDENCY_CHECK_STARTED, {})
        f_dep, p_dep, s_dep = self.dep_checker.check_dependencies(root_path, proj_info)
        all_findings.extend(f_dep)
        all_passed.extend(p_dep)
        all_skipped.extend(s_dep)

        # 4. Configuration Check
        self._publish_event(HealthCheckEvent.CONFIGURATION_CHECK_STARTED, {})
        f_cfg, p_cfg, s_cfg = self.cfg_checker.check_configuration(root_path, proj_info)
        all_findings.extend(f_cfg)
        all_passed.extend(p_cfg)
        all_skipped.extend(s_cfg)

        # 5. Environment Variable Check
        f_env, p_env, s_env = self.env_checker.check_environment(root_path)
        all_findings.extend(f_env)
        all_passed.extend(p_env)
        all_skipped.extend(s_env)

        # 6. Git Status Check
        f_git, p_git, s_git = self.git_checker.check_git(root_path)
        all_findings.extend(f_git)
        all_passed.extend(p_git)
        all_skipped.extend(s_git)

        # 7. Test Setup Check
        if params.check_tests:
            self._publish_event(HealthCheckEvent.TEST_HEALTH_CHECK_STARTED, {})
            f_tst, p_tst, s_tst = self.test_checker.check_tests(root_path)
            all_findings.extend(f_tst)
            all_passed.extend(p_tst)
            all_skipped.extend(s_tst)

        # 8. Build Configuration Check
        if params.check_build:
            self._publish_event(HealthCheckEvent.BUILD_HEALTH_CHECK_STARTED, {})
            f_bld, p_bld, s_bld = self.build_checker.check_build(root_path, proj_info)
            all_findings.extend(f_bld)
            all_passed.extend(p_bld)
            all_skipped.extend(s_bld)

        # 9. Security Health Check
        self._publish_event(HealthCheckEvent.SECURITY_CHECK_STARTED, {})
        f_sec, p_sec, s_sec = self.sec_checker.check_security(root_path)
        all_findings.extend(f_sec)
        all_passed.extend(p_sec)
        all_skipped.extend(s_sec)

        # 10. Calculate Health Score, Status, Readiness & Actions
        score, health_status, readiness, dim_scores, actions = self.scorer.evaluate_health_score(all_findings)
        self._publish_event(HealthCheckEvent.HEALTH_SCORE_CALCULATED, {"score": score, "status": health_status})

        crit_findings = [f.to_dict() for f in all_findings if f.severity in ("CRITICAL", "HIGH")]
        warn_findings = [f.to_dict() for f in all_findings if f.severity in ("MEDIUM", "LOW", "INFO")]

        # 11. Empirical Verification
        is_verified, evidence = await self.verifier.verify_health_assessment(
            root_path=root_path,
            health_score=score,
            health_status=health_status,
            findings_count=len(all_findings),
        )

        total_duration = time.time() - start_time

        result = ProjectHealthResult(
            project_name=proj_name,
            project_path=root_path,
            project_type=proj_info["project_type"],
            technology_stack=proj_info["technology_stack"],
            health_status=health_status,
            health_score=score,
            dimension_scores=dim_scores,
            critical_findings=crit_findings,
            warnings=warn_findings,
            passed_checks=all_passed,
            skipped_checks=all_skipped,
            recommended_actions=actions,
            deployment_readiness=readiness,
            execution_duration=total_duration,
            status="completed" if is_verified else "failed",
        )

        # 12. Record Operational Memory
        if is_verified and self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Check health for {proj_name}",
                    goal=root_path,
                    status=result.status,
                    capability_usage=["project_health_check"],
                    verification_evidence=evidence,
                )
            except Exception as e:
                logger.warning(f"Failed to record project_health_check experience in Mission Memory: {e}")

        self._publish_event(HealthCheckEvent.HEALTH_REPORT_GENERATED, result.to_dict())
        self._publish_event(HealthCheckEvent.CAPABILITY_COMPLETED, result.to_dict())
        logger.info(f"Successfully finished project_health_check for '{proj_name}': score={score}, status='{health_status}' in {total_duration:.3f}s!")
        return result

    def _publish_event(self, event: HealthCheckEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish project_health_check event '{event.value}': {e}")

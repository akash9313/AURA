"""
audit_project_dependencies Service Implementation.
Orchestrates read-only project dependency analysis, manifest parsing, lockfile checking,
source import usage scanning, version conflict detection, security vulnerability auditing,
health status evaluation, and Mission Memory recording.
Strictly READ-ONLY with respect to repository source code and dependency manifests!
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, Optional

from capabilities.developer.audit_project_dependencies.conflict_detector import DependencyConflictDetector
from capabilities.developer.audit_project_dependencies.configuration import AuditDependencyConfig
from capabilities.developer.audit_project_dependencies.events import AuditDependencyEvent
from capabilities.developer.audit_project_dependencies.lockfile_analyzer import LockfileAnalyzer
from capabilities.developer.audit_project_dependencies.manifest_parser import ManifestParser
from capabilities.developer.audit_project_dependencies.models import AuditInputParams, DependencyAuditResult, DependencyFinding
from capabilities.developer.audit_project_dependencies.project_analyzer import AuditProjectAnalyzer
from capabilities.developer.audit_project_dependencies.report_generator import AuditReportGenerator
from capabilities.developer.audit_project_dependencies.usage_analyzer import UsageAnalyzer
from capabilities.developer.audit_project_dependencies.vulnerability_checker import VulnerabilityChecker
from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams

logger = logging.getLogger("AURA.Capabilities.AuditDep.Service")


class AuditProjectDependenciesService:
    """
    Service executing audit_project_dependencies capability workflow.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[AuditDependencyConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or AuditDependencyConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.analyzer = AuditProjectAnalyzer()
        self.parser = ManifestParser()
        self.lockfile_analyzer = LockfileAnalyzer()
        self.usage_analyzer = UsageAnalyzer(config=self.config)
        self.conflict_detector = DependencyConflictDetector()
        self.vuln_checker = VulnerabilityChecker()
        self.report_generator = AuditReportGenerator()

    async def execute_audit(self, inputs: Dict[str, Any]) -> DependencyAuditResult:
        """
        Execute read-only audit_project_dependencies workflow.

        Args:
            inputs: Parameter dictionary.

        Returns:
            DependencyAuditResult object.
        """
        start_time = time.time()
        params = AuditInputParams.from_dict(inputs)
        logger.info(f"Starting audit_project_dependencies for inputs: {inputs}...")
        self._publish_event(AuditDependencyEvent.CAPABILITY_STARTED, {"inputs": inputs})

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
            self._publish_event(AuditDependencyEvent.CAPABILITY_FAILED, {"error": err_msg})
            return DependencyAuditResult(
                project_path=root_path,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        proj_name = os.path.basename(root_path)

        # 2. Analyze Ecosystem & Package Manager
        self._publish_event(AuditDependencyEvent.DEPENDENCY_ANALYSIS_STARTED, {"path": root_path})
        proj_info = self.analyzer.analyze_project(root_path)
        pm = proj_info["package_manager"]
        self._publish_event(AuditDependencyEvent.PACKAGE_MANAGER_DETECTED, {"package_manager": pm})

        # 3. Parse Direct Manifest Dependencies
        declared_deps = self.parser.parse_manifests(root_path, proj_info)
        self._publish_event(AuditDependencyEvent.MANIFEST_ANALYZED, {"count": len(declared_deps)})

        all_findings: List[DependencyFinding] = []

        # 4. Lockfile Analysis
        f_lck, lock_issues = self.lockfile_analyzer.analyze_lockfiles(root_path, proj_info)
        all_findings.extend(f_lck)
        self._publish_event(AuditDependencyEvent.LOCKFILE_ANALYZED, {"issues": len(lock_issues)})

        # 5. Usage & Import Analysis
        f_use, missing_list, unused_list = self.usage_analyzer.analyze_usage(root_path, declared_deps)
        all_findings.extend(f_use)

        # 6. Version Conflict Detection
        f_cnf, conflict_list = self.conflict_detector.detect_conflicts(declared_deps)
        all_findings.extend(f_cnf)
        if conflict_list:
            self._publish_event(AuditDependencyEvent.CONFLICT_DETECTED, {"conflicts": conflict_list})

        # 7. Vulnerability Audit
        sec_list = []
        if params.check_vulnerabilities:
            self._publish_event(AuditDependencyEvent.SECURITY_AUDIT_STARTED, {})
            f_sec, sec_list = self.vuln_checker.check_vulnerabilities(root_path, proj_info)
            all_findings.extend(f_sec)
            self._publish_event(AuditDependencyEvent.SECURITY_AUDIT_COMPLETED, {"vulnerabilities": len(sec_list)})

        # 8. Generate Report & Health Status
        health_status, recommendations = self.report_generator.generate_report(all_findings)

        total_duration = time.time() - start_time

        result = DependencyAuditResult(
            project_name=proj_name,
            project_path=root_path,
            package_manager=pm,
            dependency_count=len(declared_deps),
            direct_dependency_count=len(declared_deps),
            transitive_dependency_count=0,
            missing_dependencies=missing_list,
            unused_dependencies=unused_list,
            version_conflicts=conflict_list,
            lockfile_issues=lock_issues,
            security_findings=sec_list,
            outdated_dependencies=[],
            health_status=health_status,
            recommendations=recommendations,
            execution_duration=total_duration,
            status="completed",
        )

        # 9. Record Operational Memory
        if self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Audit dependencies for {proj_name}",
                    goal=root_path,
                    status=result.status,
                    capability_usage=["audit_project_dependencies"],
                    verification_evidence=result.to_dict(),
                )
            except Exception as e:
                logger.warning(f"Failed to record audit_project_dependencies in Mission Memory: {e}")

        self._publish_event(AuditDependencyEvent.DEPENDENCY_REPORT_GENERATED, result.to_dict())
        self._publish_event(AuditDependencyEvent.CAPABILITY_COMPLETED, result.to_dict())
        logger.info(f"Successfully finished audit_project_dependencies for '{proj_name}': status='{health_status}', findings={len(all_findings)} in {total_duration:.3f}s!")
        return result

    def _publish_event(self, event: AuditDependencyEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish audit_project_dependencies event '{event.value}': {e}")

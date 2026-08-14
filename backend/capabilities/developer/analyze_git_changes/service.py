"""
analyze_git_changes Service Implementation.
Orchestrates read-only Git status inspection, diff parsing, file classification,
secret detection, domain impact analysis, risk assessment, summary synthesis, and Mission Memory recording.
Strictly READ-ONLY with respect to repository source code and Git configuration!
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, Optional

from capabilities.developer.analyze_git_changes.change_analyzer import ChangeAnalyzer
from capabilities.developer.analyze_git_changes.configuration import GitAnalysisConfig
from capabilities.developer.analyze_git_changes.diff_parser import DiffParser
from capabilities.developer.analyze_git_changes.events import GitAnalysisEvent
from capabilities.developer.analyze_git_changes.file_classifier import FileClassifier
from capabilities.developer.analyze_git_changes.models import GitAnalysisInputParams, GitAnalysisResult
from capabilities.developer.analyze_git_changes.repository import GitAnalysisRepository
from capabilities.developer.analyze_git_changes.secret_detector import SecretDetector
from capabilities.developer.analyze_git_changes.summary_generator import SummaryGenerator
from capabilities.developer.analyze_git_changes.verifier import AnalysisVerifier
from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams

logger = logging.getLogger("AURA.Capabilities.GitAnalysis.Service")


class AnalyzeGitChangesService:
    """
    Service executing analyze_git_changes capability workflow.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[GitAnalysisConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or GitAnalysisConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.repo = GitAnalysisRepository()
        self.diff_parser = DiffParser()
        self.file_classifier = FileClassifier()
        self.secret_detector = SecretDetector()
        self.change_analyzer = ChangeAnalyzer()
        self.summary_generator = SummaryGenerator()
        self.verifier = AnalysisVerifier()

    async def execute_analyze_changes(self, inputs: Dict[str, Any]) -> GitAnalysisResult:
        """
        Execute read-only analyze_git_changes workflow.

        Args:
            inputs: Parameter dictionary.

        Returns:
            GitAnalysisResult payload.
        """
        start_time = time.time()
        params = GitAnalysisInputParams.from_dict(inputs)
        logger.info(f"Starting analyze_git_changes for inputs: {inputs}...")
        self._publish_event(GitAnalysisEvent.CAPABILITY_STARTED, {"inputs": inputs})

        # 1. Resolve Repository Path
        if params.repository_path and os.path.exists(params.repository_path):
            repo_path = os.path.abspath(params.repository_path)
        else:
            open_params = OpenProjectInputParams(project_name=params.repository_path, absolute_path=params.repository_path)
            meta, candidates = self.locator.locate_project(open_params)
            repo_path = meta.root_path if meta else os.getcwd()
            repo_path = os.path.abspath(repo_path)

        if not os.path.isdir(repo_path):
            err_msg = f"Repository path '{repo_path}' does not exist!"
            logger.error(err_msg)
            self._publish_event(GitAnalysisEvent.CAPABILITY_FAILED, {"error": err_msg})
            return GitAnalysisResult(
                repository_path=repo_path,
                analysis_scope=params.analysis_scope,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        self._publish_event(GitAnalysisEvent.REPOSITORY_RESOLVED, {"path": repo_path})

        # 2. Inspect Git State
        current_branch = self.repo.get_current_branch(repo_path)
        upstream = self.repo.get_upstream(repo_path)
        status_records = self.repo.get_status_records(repo_path)
        self._publish_event(GitAnalysisEvent.GIT_STATE_ANALYZED, {"branch": current_branch, "status_records": len(status_records)})

        # 3. Collect Diff
        self._publish_event(GitAnalysisEvent.DIFF_COLLECTION_STARTED, {"scope": params.analysis_scope})
        diff_text = self.repo.get_diff(
            repo_path=repo_path,
            scope=params.analysis_scope,
            commit_range=params.commit_range,
            specific_files=params.specific_files,
        )
        self._publish_event(GitAnalysisEvent.DIFF_COLLECTION_COMPLETED, {"diff_size": len(diff_text)})

        # 4. Parse Diff & Status
        parsed_info = self.diff_parser.parse_status_and_diff(status_records, diff_text)
        files_changed = parsed_info["files_changed"]

        # 5. Classify Files
        categories = self.file_classifier.classify_files(files_changed)
        self._publish_event(GitAnalysisEvent.FILES_CLASSIFIED, {"categories": list(categories.keys())})

        # 6. Detect Secrets
        sec_findings = self.secret_detector.scan_for_secrets(files_changed, diff_text)
        if sec_findings:
            self._publish_event(GitAnalysisEvent.SECURITY_CHANGE_DETECTED, {"findings": len(sec_findings)})

        # 7. Analyze Domain Impacts & Risk Level
        dep_changes, api_changes, db_changes, risk_level = self.change_analyzer.analyze_domain_impacts(
            categories=categories,
            diff_text=diff_text,
            security_findings=sec_findings,
            lines_changed_total=parsed_info["lines_added"] + parsed_info["lines_deleted"],
        )

        if dep_changes:
            self._publish_event(GitAnalysisEvent.DEPENDENCY_CHANGES_DETECTED, {"count": len(dep_changes)})
        if api_changes:
            self._publish_event(GitAnalysisEvent.API_CHANGES_DETECTED, {"count": len(api_changes)})

        total_duration = time.time() - start_time

        result = GitAnalysisResult(
            repository_path=repo_path,
            branch=current_branch,
            base_branch=params.base_branch,
            upstream=upstream,
            analysis_scope=params.analysis_scope,
            commit_range=params.commit_range,
            files_changed=files_changed,
            files_added=parsed_info["files_added"],
            files_modified=parsed_info["files_modified"],
            files_deleted=parsed_info["files_deleted"],
            files_renamed=parsed_info["files_renamed"],
            lines_added=parsed_info["lines_added"],
            lines_deleted=parsed_info["lines_deleted"],
            file_categories=categories,
            dependency_changes=dep_changes,
            api_changes=api_changes,
            database_changes=db_changes,
            security_findings=sec_findings,
            risk_level=risk_level,
            execution_duration=total_duration,
            status="completed",
        )

        # 8. Generate Change Summary
        result.summary = self.summary_generator.generate_summary(result)
        self._publish_event(GitAnalysisEvent.CHANGE_SUMMARY_GENERATED, {"summary": result.summary})

        # 9. Verify Analysis
        self._publish_event(GitAnalysisEvent.CHANGE_VERIFICATION_STARTED, {})
        v_ok, v_reason = self.verifier.verify_analysis(result.to_dict())
        result.verification_status = "VERIFIED" if v_ok else "FAILED"
        self._publish_event(GitAnalysisEvent.CHANGE_VERIFIED, {"verified": v_ok, "reason": v_reason})

        # 10. Record Operational Memory
        if self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Analyze Git Changes: {params.analysis_scope}",
                    goal=repo_path,
                    status=result.status,
                    capability_usage=["analyze_git_changes"],
                    verification_evidence=result.to_dict(),
                )
            except Exception as e:
                logger.warning(f"Failed to record analyze_git_changes in Mission Memory: {e}")

        self._publish_event(GitAnalysisEvent.CAPABILITY_COMPLETED, result.to_dict())
        logger.info(f"Finished analyze_git_changes for '{repo_path}': files={len(files_changed)}, risk='{risk_level}' in {total_duration:.3f}s")
        return result

    def _publish_event(self, event: GitAnalysisEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish analyze_git_changes event '{event.value}': {e}")

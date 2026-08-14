import asyncio
import logging
import os
import time
from typing import Any, Dict, Optional

from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams
from capabilities.developer.review_code_changes.configuration import ReviewCodeConfig
from capabilities.developer.review_code_changes.diff_analyzer import DiffAnalyzer
from capabilities.developer.review_code_changes.events import ReviewCodeEvent
from capabilities.developer.review_code_changes.models import ReviewCodeResult, ReviewFinding, ReviewInputParams
from capabilities.developer.review_code_changes.reviewer import CodeReviewer
from capabilities.developer.review_code_changes.security_analyzer import SecurityAnalyzer
from capabilities.developer.review_code_changes.static_analyzer import StaticAnalyzer
from capabilities.developer.review_code_changes.test_analyzer import TestAnalyzer
from capabilities.developer.review_code_changes.verifier import ReviewVerifier

logger = logging.getLogger("AURA.Capabilities.ReviewCode.Service")


class ReviewCodeChangesService:
    def __init__(
        self,
        bus: Any = None,
        config: Optional[ReviewCodeConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or ReviewCodeConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.diff_analyzer = DiffAnalyzer()
        self.security_analyzer = SecurityAnalyzer(config=self.config)
        self.static_analyzer = StaticAnalyzer()
        self.test_analyzer = TestAnalyzer()
        self.reviewer = CodeReviewer(config=self.config)
        self.verifier = ReviewVerifier()

    async def execute_review_code(self, inputs: Dict[str, Any]) -> ReviewCodeResult:
        start_time = time.time()
        params = ReviewInputParams.from_dict(inputs)
        self._publish_event(ReviewCodeEvent.CAPABILITY_STARTED, {"inputs": inputs})

        target_path = params.repository_path or params.project_path
        if target_path and os.path.exists(target_path):
            root_path = os.path.abspath(target_path)
        else:
            open_params = OpenProjectInputParams(project_name=target_path, absolute_path=target_path)
            meta, candidates = self.locator.locate_project(open_params)
            root_path = meta.root_path if meta else os.getcwd()
            root_path = os.path.abspath(root_path)

        if not os.path.isdir(root_path):
            err_msg = f"Repository path '{root_path}' does not exist!"
            self._publish_event(ReviewCodeEvent.CAPABILITY_FAILED, {"error": err_msg})
            return ReviewCodeResult(
                repository_path=root_path,
                review_scope=params.review_scope,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        self._publish_event(ReviewCodeEvent.REVIEW_SCOPE_RESOLVED, {"path": root_path, "scope": params.review_scope})

        changed_files, file_contents, raw_diff = self.diff_analyzer.analyze_scope_and_diff(
            root_path=root_path,
            review_scope=params.review_scope,
            specific_files=params.specific_files,
            commit_hash=params.commit_hash,
            commit_range=params.commit_range,
        )
        self._publish_event(ReviewCodeEvent.FILES_ANALYZED, {"count": len(changed_files), "files": changed_files})

        self._publish_event(ReviewCodeEvent.SECURITY_ANALYSIS_STARTED, {})
        sec_findings, sec_counts = self.security_analyzer.analyze_security(file_contents)
        self._publish_event(ReviewCodeEvent.SECURITY_ANALYSIS_COMPLETED, sec_counts)

        self._publish_event(ReviewCodeEvent.STATIC_ANALYSIS_STARTED, {})
        stat_findings, stat_stats = self.static_analyzer.analyze_static_quality(file_contents)
        self._publish_event(ReviewCodeEvent.STATIC_ANALYSIS_COMPLETED, stat_stats)

        tst_findings, tst_stats = self.test_analyzer.analyze_test_coverage(root_path, changed_files)

        all_raw_findings = sec_findings + stat_findings + tst_findings
        for f in all_raw_findings:
            self._publish_event(ReviewCodeEvent.FINDING_CREATED, f.to_dict())

        final_findings, overall_risk, readiness, confidence = self.reviewer.process_and_evaluate_findings(
            raw_findings=all_raw_findings,
            severity_threshold=params.severity_threshold,
        )

        is_verified, evidence = await self.verifier.verify_review_execution(
            root_path=root_path,
            review_scope=params.review_scope,
            files_reviewed=changed_files,
            findings_count=len(final_findings),
        )

        total_duration = time.time() - start_time

        result = ReviewCodeResult(
            repository_path=root_path,
            review_scope=params.review_scope,
            files_reviewed=changed_files,
            findings=[f.to_dict() for f in final_findings],
            test_analysis=tst_stats,
            static_analysis=stat_stats,
            security_analysis=sec_counts,
            overall_risk=overall_risk,
            release_readiness=readiness,
            review_confidence=confidence,
            execution_duration=total_duration,
            status="completed" if is_verified else "failed",
        )

        if is_verified and self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Review code changes in {os.path.basename(root_path)}",
                    goal=root_path,
                    status="completed",
                    capability_usage=["review_code_changes"],
                    verification_evidence=evidence,
                )
            except Exception:
                pass

        self._publish_event(ReviewCodeEvent.REVIEW_COMPLETED, result.to_dict())
        return result

    def _publish_event(self, event: ReviewCodeEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish review_code_changes event '{event.value}': {e}")

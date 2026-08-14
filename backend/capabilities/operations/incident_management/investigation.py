"""
incident_management Investigation Engine.
Executes structured 8-step incident investigation, evidence gathering, correlation analysis, and evidence-based root cause synthesis.
"""

import time
from typing import Any, Dict, List, Optional

from capabilities.operations.incident_management.correlation_engine import CorrelationEngine
from capabilities.operations.incident_management.evidence_collector import EvidenceCollector
from capabilities.operations.incident_management.impact_analyzer import ImpactAnalyzer
from capabilities.operations.incident_management.models import IncidentModel
from capabilities.operations.incident_management.recovery_advisor import RecoveryAdvisor
from capabilities.operations.incident_management.severity_engine import SeverityEngine
from capabilities.operations.incident_management.timeline import TimelineBuilder


class InvestigationEngine:
    """Executes structured investigation workflows for production incidents."""

    def __init__(self, config: Optional[Any] = None):
        self.evidence_collector = EvidenceCollector(config)
        self.timeline_builder = TimelineBuilder(config)

    def investigate(
        self,
        incident: IncidentModel,
        project_path: Optional[str] = None,
        fresh_evidence: Optional[Dict[str, Any]] = None,
    ) -> IncidentModel:
        """
        Executes complete 8-step investigation workflow on an incident.
        Updates incident timeline, evidence, impact, root cause, and recovery recommendations.
        """
        now = time.time()
        if not incident.investigation_started_at:
            incident.investigation_started_at = now
        incident.status = "INVESTIGATING"

        self.timeline_builder.add_entry(
            incident.timeline,
            event_type="INVESTIGATION_STARTED",
            summary="Structured incident investigation initiated.",
            timestamp=now,
        )

        # Step 1: Collect Fresh/Extended Evidence
        new_evidence = self.evidence_collector.collect(
            project_path=project_path,
            deployment_id=incident.deployment_id,
            evidence_payload=fresh_evidence,
        )
        for item in new_evidence:
            if item not in incident.evidence:
                incident.evidence.append(item)

        # Step 2: Impact Re-evaluation
        incident.impact = ImpactAnalyzer.analyze(
            environment=incident.environment,
            symptoms=incident.symptoms,
            affected_endpoints=incident.affected_endpoints,
            evidence=incident.evidence,
            start_time=incident.created_at,
        )

        # Step 3: Correlation Analysis
        correlations = CorrelationEngine.correlate(
            incident_time=incident.created_at,
            deployment_id=incident.deployment_id,
            release_version=incident.release_version,
            commit_hash=incident.commit_hash,
            affected_endpoints=incident.affected_endpoints,
            evidence=incident.evidence,
        )
        incident.suspected_causes = correlations

        # Step 4: Root Cause Determination
        root_cause_info = self._determine_root_cause(incident, correlations)
        incident.root_cause = root_cause_info["root_cause"]
        incident.root_cause_confidence = root_cause_info["confidence_label"]
        incident.confidence = root_cause_info["confidence_score"]

        # Step 5: Recovery Recommendations
        incident.recovery_actions = RecoveryAdvisor.recommend(
            severity=incident.severity,
            correlations=correlations,
            root_cause=incident.root_cause,
            deployment_id=incident.deployment_id,
            symptoms=incident.symptoms,
        )

        # Record Investigation Completed in Timeline
        self.timeline_builder.add_entry(
            incident.timeline,
            event_type="INVESTIGATION_COMPLETED",
            summary=f"Investigation completed. Root cause: {incident.root_cause.get('cause', 'UNKNOWN')} ({incident.root_cause_confidence}).",
            timestamp=time.time(),
        )

        return incident

    def _determine_root_cause(
        self,
        incident: IncidentModel,
        correlations: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Determines evidence-backed root cause estimation.
        Returns KNOWN, LIKELY, POSSIBLE, or UNKNOWN with confidence score and contradicting evidence.
        """
        strong_corrs = [c for c in correlations if c.get("label") == "STRONG_CORRELATION"]
        confirmed_corrs = [c for c in correlations if c.get("label") == "CONFIRMED_CAUSE"]
        temporal_corrs = [c for c in correlations if c.get("label") == "TEMPORAL_CORRELATION"]

        contradicting = []
        # Check if symptoms contradict deployment timing
        if not correlations and incident.deployment_id:
            contradicting.append("Deployment exists but no temporal or code correlation was found with symptoms.")

        if confirmed_corrs:
            c = confirmed_corrs[0]
            return {
                "root_cause": {
                    "cause": f"Confirmed defect in change '{c.get('target_id')}'",
                    "evidence": [c.get("summary")],
                    "confidence": 0.95,
                    "contradicting_evidence": contradicting,
                },
                "confidence_label": "KNOWN",
                "confidence_score": 0.95,
            }
        elif strong_corrs:
            c = strong_corrs[0]
            return {
                "root_cause": {
                    "cause": f"Likely regression introduced by commit/change '{c.get('target_id')}'",
                    "evidence": [c.get("summary")],
                    "confidence": 0.8,
                    "contradicting_evidence": contradicting,
                },
                "confidence_label": "LIKELY",
                "confidence_score": 0.8,
            }
        elif temporal_corrs:
            c = temporal_corrs[0]
            return {
                "root_cause": {
                    "cause": f"Possible correlation with deployment/change '{c.get('target_id')}'",
                    "evidence": [c.get("summary")],
                    "confidence": 0.55,
                    "contradicting_evidence": contradicting,
                },
                "confidence_label": "POSSIBLE",
                "confidence_score": 0.55,
            }
        else:
            return {
                "root_cause": {
                    "cause": "Root cause unknown. Insufficient empirical evidence to pinpoint source.",
                    "evidence": ["Reported symptoms match no recent repository changes or deployments."],
                    "confidence": 0.2,
                    "contradicting_evidence": contradicting,
                },
                "confidence_label": "UNKNOWN",
                "confidence_score": 0.2,
            }

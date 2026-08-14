"""
incident_management Service Implementation.
Master orchestrator for production incident creation, investigation, deduplication, fingerprinting, evidence correlation, impact assessment, recovery recommendation, resolution verification, and closure.
"""

import asyncio
import logging
import os
import time
import uuid
from typing import Any, Dict, List, Optional

from capabilities.operations.incident_management.configuration import IncidentManagementConfig
from capabilities.operations.incident_management.correlation_engine import CorrelationEngine
from capabilities.operations.incident_management.events import IncidentManagementEvent
from capabilities.operations.incident_management.evidence_collector import EvidenceCollector
from capabilities.operations.incident_management.impact_analyzer import ImpactAnalyzer
from capabilities.operations.incident_management.incident_detector import IncidentDetector
from capabilities.operations.incident_management.incident_store import IncidentStore
from capabilities.operations.incident_management.investigation import InvestigationEngine
from capabilities.operations.incident_management.models import (
    IncidentInputParams,
    IncidentManagementResult,
    IncidentModel,
    SupportedOperation,
)
from capabilities.operations.incident_management.recovery_advisor import RecoveryAdvisor
from capabilities.operations.incident_management.resolution_verifier import ResolutionVerifier
from capabilities.operations.incident_management.severity_engine import SeverityEngine
from capabilities.operations.incident_management.timeline import TimelineBuilder

logger = logging.getLogger("AURA.Operations.IncidentManagement")


class IncidentManagementService:
    """Service layer for incident_management capability."""

    def __init__(
        self,
        bus: Optional[Any] = None,
        config: Optional[IncidentManagementConfig] = None,
        memory_service: Optional[Any] = None,
        store: Optional[IncidentStore] = None,
    ):
        self.bus = bus
        self.config = config or IncidentManagementConfig()
        self.memory_service = memory_service
        self.store = store or IncidentStore(self.config)
        self.evidence_collector = EvidenceCollector(self.config)
        self.timeline_builder = TimelineBuilder(self.config)
        self.investigation_engine = InvestigationEngine(self.config)

    def _publish(self, event: IncidentManagementEvent, payload: Dict[str, Any]) -> None:
        """Helper to publish events safely to EventBus."""
        if self.bus and hasattr(self.bus, "publish"):
            try:
                self.bus.publish(event.value, payload)
            except Exception as e:
                logger.warning(f"Failed to publish event {event.value}: {e}")

    def _resolve_project_name(self, params: IncidentInputParams) -> str:
        """Extracts project name from project_path or params."""
        if params.project_path:
            return os.path.basename(os.path.normpath(params.project_path))
        return "production_app"

    async def execute(self, params: IncidentInputParams) -> IncidentManagementResult:
        """
        Executes requested operation on incident management subsystem.
        """
        start_time = time.time()
        self._publish(IncidentManagementEvent.CAPABILITY_STARTED, {"operation": params.operation})

        # Load existing disk store if project_path provided
        if params.project_path:
            self.store.load_from_disk(params.project_path)

        try:
            op = params.operation.upper()

            if op == SupportedOperation.CREATE_INCIDENT.value:
                res = await self._create_incident(params, start_time)
            elif op == SupportedOperation.GET_INCIDENT.value:
                res = await self._get_incident(params, start_time)
            elif op == SupportedOperation.LIST_INCIDENTS.value:
                res = await self._list_incidents(params, start_time)
            elif op == SupportedOperation.INVESTIGATE_INCIDENT.value:
                res = await self._investigate_incident(params, start_time)
            elif op == SupportedOperation.UPDATE_INCIDENT.value:
                res = await self._update_incident(params, start_time)
            elif op == SupportedOperation.ACKNOWLEDGE_INCIDENT.value:
                res = await self._acknowledge_incident(params, start_time)
            elif op == SupportedOperation.RESOLVE_INCIDENT.value:
                res = await self._resolve_incident(params, start_time)
            elif op == SupportedOperation.CLOSE_INCIDENT.value:
                res = await self._close_incident(params, start_time)
            elif op == SupportedOperation.REOPEN_INCIDENT.value:
                res = await self._reopen_incident(params, start_time)
            else:
                raise ValueError(f"Unsupported operation '{params.operation}'.")

            # Persist store to disk if project_path provided
            if params.project_path:
                self.store.save_to_disk(params.project_path)

            self._publish(IncidentManagementEvent.CAPABILITY_COMPLETED, res.to_dict())
            return res

        except Exception as e:
            exec_duration = time.time() - start_time
            logger.error(f"incident_management capability failed: {e}", exc_info=True)
            res = IncidentManagementResult(
                execution_duration=exec_duration,
                execution_status="failed",
                error=str(e),
            )
            self._publish(IncidentManagementEvent.INCIDENT_FAILED, {"error": str(e)})
            return res

    async def _create_incident(
        self,
        params: IncidentInputParams,
        start_time: float,
    ) -> IncidentManagementResult:
        """Handles CREATE_INCIDENT operation with fingerprint deduplication."""
        proj_name = self._resolve_project_name(params)
        svc_name = params.affected_services[0] if params.affected_services else "core-service"
        ep_name = params.affected_endpoints[0] if params.affected_endpoints else "endpoint"

        # Compute deterministic fingerprint
        fp = IncidentDetector.generate_fingerprint(
            project=proj_name,
            environment=params.environment,
            service=svc_name,
            endpoint=ep_name,
            failure_category=params.source,
            deployment_id=params.deployment_id,
        )

        # Deduplication check: Search for existing active incident with matching fingerprint
        active_inc = self.store.find_active_by_fingerprint(fp)
        if active_inc:
            # Update existing active incident instead of creating a duplicate!
            self.timeline_builder.add_entry(
                active_inc.timeline,
                event_type="INCIDENT_RECURRENCE_DETECTED",
                summary=f"Recurrent failure signal received from source '{params.source}'. Deduplicated into active incident.",
            )
            if params.symptoms:
                for sym in params.symptoms:
                    if sym not in active_inc.symptoms:
                        active_inc.symptoms.append(sym)

            # Check for escalation
            old_sev = active_inc.severity
            new_sev = SeverityEngine.evaluate(
                environment=active_inc.environment,
                symptoms=active_inc.symptoms,
                affected_endpoints=active_inc.affected_endpoints,
                impact_data=active_inc.impact,
                requested_severity=params.severity,
            )
            if new_sev != old_sev and SeverityEngine.SEVERITY_HIERARCHY.index(new_sev) > SeverityEngine.SEVERITY_HIERARCHY.index(old_sev):
                active_inc.severity = new_sev
                active_inc.escalation_level += 1
                self.timeline_builder.add_entry(
                    active_inc.timeline,
                    event_type="SEVERITY_ESCALATED",
                    summary=f"Severity escalated from {old_sev} to {new_sev} due to recurrent failure signals.",
                )
                self._publish(IncidentManagementEvent.INCIDENT_SEVERITY_CHANGED, {
                    "incident_id": active_inc.incident_id,
                    "old_severity": old_sev,
                    "new_severity": new_sev,
                })
                self._publish(IncidentManagementEvent.INCIDENT_ESCALATED, {
                    "incident_id": active_inc.incident_id,
                    "severity": new_sev,
                })

            self.store.save(active_inc)
            self._publish(IncidentManagementEvent.INCIDENT_UPDATED, active_inc.to_dict())

            exec_duration = time.time() - start_time
            return IncidentManagementResult(
                incident_id=active_inc.incident_id,
                title=active_inc.title,
                status=active_inc.status,
                severity=active_inc.severity,
                project=active_inc.project,
                environment=active_inc.environment,
                deployment_id=active_inc.deployment_id,
                release_version=active_inc.release_version,
                commit_hash=active_inc.commit_hash,
                impact=active_inc.impact,
                symptoms=active_inc.symptoms,
                timeline=active_inc.timeline,
                evidence=active_inc.evidence,
                suspected_causes=active_inc.suspected_causes,
                root_cause=active_inc.root_cause,
                root_cause_confidence=active_inc.root_cause_confidence,
                recommended_actions=active_inc.recovery_actions,
                execution_duration=exec_duration,
                execution_status="completed",
            )

        # Create new incident
        inc_id = params.incident_id or f"inc-{uuid.uuid4().hex[:8]}"

        initial_impact = ImpactAnalyzer.analyze(
            environment=params.environment,
            symptoms=params.symptoms,
            affected_endpoints=params.affected_endpoints,
            evidence=[params.evidence_payload] if params.evidence_payload else None,
            start_time=time.time(),
        )

        initial_sev = SeverityEngine.evaluate(
            environment=params.environment,
            symptoms=params.symptoms,
            affected_endpoints=params.affected_endpoints,
            impact_data=initial_impact,
            requested_severity=params.severity,
        )

        title = params.title or IncidentDetector.synthesize_title(
            severity=initial_sev,
            environment=params.environment,
            symptoms=params.symptoms,
            affected_endpoints=params.affected_endpoints,
            project=proj_name,
        )

        description = params.description or f"Production incident detected from source '{params.source}'."

        timeline: List[Dict[str, Any]] = []
        self.timeline_builder.add_entry(
            timeline,
            event_type="INCIDENT_CREATED",
            summary=f"Incident {initial_sev} created from source '{params.source}'.",
            source=params.source,
        )

        evidence = self.evidence_collector.collect(
            project_path=params.project_path,
            deployment_id=params.deployment_id,
            evidence_payload=params.evidence_payload,
        )

        incident = IncidentModel(
            incident_id=inc_id,
            fingerprint=fp,
            title=title,
            description=description,
            status="OPEN",
            severity=initial_sev,
            environment=params.environment,
            project=proj_name,
            deployment_id=params.deployment_id,
            release_version=params.release_version,
            commit_hash=params.commit_hash,
            created_at=time.time(),
            affected_services=params.affected_services or [svc_name],
            affected_endpoints=params.affected_endpoints,
            symptoms=params.symptoms,
            impact=initial_impact,
            evidence=evidence,
            timeline=timeline,
        )

        self._publish(IncidentManagementEvent.INCIDENT_DETECTED, {"incident_id": inc_id, "severity": initial_sev})
        self._publish(IncidentManagementEvent.INCIDENT_CREATED, incident.to_dict())

        # Run investigation automatically on creation
        self._publish(IncidentManagementEvent.INCIDENT_INVESTIGATION_STARTED, {"incident_id": inc_id})
        incident = self.investigation_engine.investigate(
            incident=incident,
            project_path=params.project_path,
            fresh_evidence=params.evidence_payload,
        )
        self._publish(IncidentManagementEvent.INCIDENT_EVIDENCE_COLLECTED, {"incident_id": inc_id})
        self._publish(IncidentManagementEvent.INCIDENT_RECOVERY_RECOMMENDED, {
            "incident_id": inc_id,
            "recommendations": incident.recovery_actions,
        })

        self.store.save(incident)

        exec_duration = time.time() - start_time
        return IncidentManagementResult(
            incident_id=incident.incident_id,
            title=incident.title,
            status=incident.status,
            severity=incident.severity,
            project=incident.project,
            environment=incident.environment,
            deployment_id=incident.deployment_id,
            release_version=incident.release_version,
            commit_hash=incident.commit_hash,
            impact=incident.impact,
            symptoms=incident.symptoms,
            timeline=incident.timeline,
            evidence=incident.evidence,
            suspected_causes=incident.suspected_causes,
            root_cause=incident.root_cause,
            root_cause_confidence=incident.root_cause_confidence,
            recommended_actions=incident.recovery_actions,
            execution_duration=exec_duration,
            execution_status="completed",
        )

    async def _get_incident(
        self,
        params: IncidentInputParams,
        start_time: float,
    ) -> IncidentManagementResult:
        """Handles GET_INCIDENT operation."""
        if not params.incident_id:
            raise ValueError("incident_id must be provided for GET_INCIDENT operation.")

        inc = self.store.get(params.incident_id)
        if not inc:
            raise ValueError(f"Incident '{params.incident_id}' not found.")

        exec_duration = time.time() - start_time
        return IncidentManagementResult(
            incident_id=inc.incident_id,
            title=inc.title,
            status=inc.status,
            severity=inc.severity,
            project=inc.project,
            environment=inc.environment,
            deployment_id=inc.deployment_id,
            release_version=inc.release_version,
            commit_hash=inc.commit_hash,
            impact=inc.impact,
            symptoms=inc.symptoms,
            timeline=inc.timeline,
            evidence=inc.evidence,
            suspected_causes=inc.suspected_causes,
            root_cause=inc.root_cause,
            root_cause_confidence=inc.root_cause_confidence,
            recommended_actions=inc.recovery_actions,
            verification_status="VERIFIED" if inc.status == "RESOLVED" else "NOT_VERIFIED",
            resolution_status=inc.status,
            execution_duration=exec_duration,
            execution_status="completed",
        )

    async def _list_incidents(
        self,
        params: IncidentInputParams,
        start_time: float,
    ) -> IncidentManagementResult:
        """Handles LIST_INCIDENTS operation."""
        items = self.store.list_incidents(filters=params.filters)
        serialized_items = [inc.to_dict() for inc in items]

        exec_duration = time.time() - start_time
        return IncidentManagementResult(
            incidents_list=serialized_items,
            execution_duration=exec_duration,
            execution_status="completed",
        )

    async def _investigate_incident(
        self,
        params: IncidentInputParams,
        start_time: float,
    ) -> IncidentManagementResult:
        """Handles INVESTIGATE_INCIDENT operation."""
        if not params.incident_id:
            return await self._create_incident(params, start_time)

        inc = self.store.get(params.incident_id)
        if not inc:
            raise ValueError(f"Incident '{params.incident_id}' not found.")

        self._publish(IncidentManagementEvent.INCIDENT_INVESTIGATION_STARTED, {"incident_id": inc.incident_id})

        inc = self.investigation_engine.investigate(
            incident=inc,
            project_path=params.project_path,
            fresh_evidence=params.evidence_payload,
        )

        self.store.save(inc)
        self._publish(IncidentManagementEvent.INCIDENT_EVIDENCE_COLLECTED, {"incident_id": inc.incident_id})
        self._publish(IncidentManagementEvent.INCIDENT_RECOVERY_RECOMMENDED, {
            "incident_id": inc.incident_id,
            "recommendations": inc.recovery_actions,
        })

        exec_duration = time.time() - start_time
        return IncidentManagementResult(
            incident_id=inc.incident_id,
            title=inc.title,
            status=inc.status,
            severity=inc.severity,
            project=inc.project,
            environment=inc.environment,
            deployment_id=inc.deployment_id,
            release_version=inc.release_version,
            commit_hash=inc.commit_hash,
            impact=inc.impact,
            symptoms=inc.symptoms,
            timeline=inc.timeline,
            evidence=inc.evidence,
            suspected_causes=inc.suspected_causes,
            root_cause=inc.root_cause,
            root_cause_confidence=inc.root_cause_confidence,
            recommended_actions=inc.recovery_actions,
            execution_duration=exec_duration,
            execution_status="completed",
        )

    async def _update_incident(
        self,
        params: IncidentInputParams,
        start_time: float,
    ) -> IncidentManagementResult:
        """Handles UPDATE_INCIDENT operation."""
        if not params.incident_id:
            raise ValueError("incident_id must be provided for UPDATE_INCIDENT operation.")

        inc = self.store.get(params.incident_id)
        if not inc:
            raise ValueError(f"Incident '{params.incident_id}' not found.")

        if params.title:
            inc.title = params.title
        if params.description:
            inc.description = params.description
        if params.severity:
            old_sev = inc.severity
            inc.severity = params.severity
            self._publish(IncidentManagementEvent.INCIDENT_SEVERITY_CHANGED, {
                "incident_id": inc.incident_id,
                "old_severity": old_sev,
                "new_severity": inc.severity,
            })
        if params.symptoms:
            for s in params.symptoms:
                if s not in inc.symptoms:
                    inc.symptoms.append(s)

        self.timeline_builder.add_entry(
            inc.timeline,
            event_type="INCIDENT_UPDATED",
            summary="Incident details updated.",
        )

        self.store.save(inc)
        self._publish(IncidentManagementEvent.INCIDENT_UPDATED, inc.to_dict())

        exec_duration = time.time() - start_time
        return IncidentManagementResult(
            incident_id=inc.incident_id,
            title=inc.title,
            status=inc.status,
            severity=inc.severity,
            project=inc.project,
            environment=inc.environment,
            deployment_id=inc.deployment_id,
            release_version=inc.release_version,
            commit_hash=inc.commit_hash,
            impact=inc.impact,
            symptoms=inc.symptoms,
            timeline=inc.timeline,
            evidence=inc.evidence,
            suspected_causes=inc.suspected_causes,
            root_cause=inc.root_cause,
            root_cause_confidence=inc.root_cause_confidence,
            recommended_actions=inc.recovery_actions,
            execution_duration=exec_duration,
            execution_status="completed",
        )

    async def _acknowledge_incident(
        self,
        params: IncidentInputParams,
        start_time: float,
    ) -> IncidentManagementResult:
        """Handles ACKNOWLEDGE_INCIDENT operation."""
        if not params.incident_id:
            raise ValueError("incident_id must be provided for ACKNOWLEDGE_INCIDENT operation.")

        inc = self.store.get(params.incident_id)
        if not inc:
            raise ValueError(f"Incident '{params.incident_id}' not found.")

        now = time.time()
        inc.acknowledged_at = now
        inc.acknowledged_by = params.acknowledged_by or "Operator"
        if inc.status in ("DETECTED", "OPEN", "INVESTIGATING"):
            inc.status = "ACKNOWLEDGED"

        reason_str = f" Reason: {params.acknowledge_reason}" if params.acknowledge_reason else ""
        self.timeline_builder.add_entry(
            inc.timeline,
            event_type="INCIDENT_ACKNOWLEDGED",
            summary=f"Incident acknowledged by {inc.acknowledged_by}.{reason_str}",
            timestamp=now,
        )

        self.store.save(inc)
        self._publish(IncidentManagementEvent.INCIDENT_ACKNOWLEDGED, {
            "incident_id": inc.incident_id,
            "acknowledged_by": inc.acknowledged_by,
            "acknowledged_at": now,
        })

        exec_duration = time.time() - start_time
        return IncidentManagementResult(
            incident_id=inc.incident_id,
            title=inc.title,
            status=inc.status,
            severity=inc.severity,
            project=inc.project,
            environment=inc.environment,
            deployment_id=inc.deployment_id,
            release_version=inc.release_version,
            commit_hash=inc.commit_hash,
            impact=inc.impact,
            symptoms=inc.symptoms,
            timeline=inc.timeline,
            evidence=inc.evidence,
            suspected_causes=inc.suspected_causes,
            root_cause=inc.root_cause,
            root_cause_confidence=inc.root_cause_confidence,
            recommended_actions=inc.recovery_actions,
            execution_duration=exec_duration,
            execution_status="completed",
        )

    async def _resolve_incident(
        self,
        params: IncidentInputParams,
        start_time: float,
    ) -> IncidentManagementResult:
        """Handles RESOLVE_INCIDENT operation with empirical verification."""
        if not params.incident_id:
            raise ValueError("incident_id must be provided for RESOLVE_INCIDENT operation.")

        inc = self.store.get(params.incident_id)
        if not inc:
            raise ValueError(f"Incident '{params.incident_id}' not found.")

        self._publish(IncidentManagementEvent.INCIDENT_RESOLUTION_STARTED, {"incident_id": inc.incident_id})

        verification_res = ResolutionVerifier.verify(
            incident=inc,
            manual_override=params.manual_override,
            verification_payload=params.evidence_payload,
        )

        if verification_res["verified"]:
            now = time.time()
            inc.resolved_at = now
            inc.status = "RESOLVED"
            inc.verification_results = verification_res

            self.timeline_builder.add_entry(
                inc.timeline,
                event_type="INCIDENT_RESOLVED",
                summary=f"Incident resolved ({verification_res['verification_status']}). {verification_res['details']}",
                timestamp=now,
            )

            self.store.save(inc)
            self._publish(IncidentManagementEvent.INCIDENT_RESOLUTION_VERIFIED, {"incident_id": inc.incident_id})
            self._publish(IncidentManagementEvent.INCIDENT_RESOLVED, inc.to_dict())

            exec_duration = time.time() - start_time
            return IncidentManagementResult(
                incident_id=inc.incident_id,
                title=inc.title,
                status=inc.status,
                severity=inc.severity,
                project=inc.project,
                environment=inc.environment,
                deployment_id=inc.deployment_id,
                release_version=inc.release_version,
                commit_hash=inc.commit_hash,
                impact=inc.impact,
                symptoms=inc.symptoms,
                timeline=inc.timeline,
                evidence=inc.evidence,
                suspected_causes=inc.suspected_causes,
                root_cause=inc.root_cause,
                root_cause_confidence=inc.root_cause_confidence,
                recommended_actions=inc.recovery_actions,
                verification_status=verification_res["verification_status"],
                resolution_status="RESOLVED",
                execution_duration=exec_duration,
                execution_status="completed",
            )
        else:
            inc.status = "MONITORING"
            self.timeline_builder.add_entry(
                inc.timeline,
                event_type="RESOLUTION_VERIFICATION_FAILED",
                summary=f"Resolution verification failed: {verification_res['details']}",
            )
            self.store.save(inc)
            self._publish(IncidentManagementEvent.INCIDENT_FAILED, {
                "incident_id": inc.incident_id,
                "reason": verification_res["details"],
            })

            exec_duration = time.time() - start_time
            return IncidentManagementResult(
                incident_id=inc.incident_id,
                title=inc.title,
                status=inc.status,
                severity=inc.severity,
                project=inc.project,
                environment=inc.environment,
                verification_status="FAILED_VERIFICATION",
                resolution_status="UNRESOLVED",
                execution_duration=exec_duration,
                execution_status="completed",
                error=verification_res["details"],
            )

    async def _close_incident(
        self,
        params: IncidentInputParams,
        start_time: float,
    ) -> IncidentManagementResult:
        """Handles CLOSE_INCIDENT operation."""
        if not params.incident_id:
            raise ValueError("incident_id must be provided for CLOSE_INCIDENT operation.")

        inc = self.store.get(params.incident_id)
        if not inc:
            raise ValueError(f"Incident '{params.incident_id}' not found.")

        now = time.time()
        inc.closed_at = now
        inc.status = "CLOSED"

        if params.close_reason:
            inc.recommended_followup.append(f"Close note: {params.close_reason}")

        self.timeline_builder.add_entry(
            inc.timeline,
            event_type="INCIDENT_CLOSED",
            summary="Incident finalized and closed.",
            timestamp=now,
        )

        # Record in Mission Memory if available
        if self.memory_service and hasattr(self.memory_service, "record_mission_lesson"):
            try:
                self.memory_service.record_mission_lesson({
                    "incident_id": inc.incident_id,
                    "severity": inc.severity,
                    "project": inc.project,
                    "deployment_id": inc.deployment_id,
                    "root_cause": inc.root_cause.get("cause"),
                    "resolution": inc.status,
                })
            except Exception:
                pass

        self.store.save(inc)
        self._publish(IncidentManagementEvent.INCIDENT_CLOSED, inc.to_dict())

        exec_duration = time.time() - start_time
        return IncidentManagementResult(
            incident_id=inc.incident_id,
            title=inc.title,
            status=inc.status,
            severity=inc.severity,
            project=inc.project,
            environment=inc.environment,
            deployment_id=inc.deployment_id,
            release_version=inc.release_version,
            commit_hash=inc.commit_hash,
            impact=inc.impact,
            symptoms=inc.symptoms,
            timeline=inc.timeline,
            evidence=inc.evidence,
            suspected_causes=inc.suspected_causes,
            root_cause=inc.root_cause,
            root_cause_confidence=inc.root_cause_confidence,
            recommended_actions=inc.recovery_actions,
            verification_status="FINALIZED",
            resolution_status="CLOSED",
            execution_duration=exec_duration,
            execution_status="completed",
        )

    async def _reopen_incident(
        self,
        params: IncidentInputParams,
        start_time: float,
    ) -> IncidentManagementResult:
        """Handles REOPEN_INCIDENT operation."""
        if not params.incident_id:
            raise ValueError("incident_id must be provided for REOPEN_INCIDENT operation.")

        inc = self.store.get(params.incident_id)
        if not inc:
            raise ValueError(f"Incident '{params.incident_id}' not found.")

        now = time.time()
        inc.status = "REOPENED"
        inc.resolved_at = None
        inc.closed_at = None

        reason_str = f" Reason: {params.reopen_reason}" if params.reopen_reason else ""
        self.timeline_builder.add_entry(
            inc.timeline,
            event_type="INCIDENT_REOPENED",
            summary=f"Incident reopened due to recurring failure signals.{reason_str}",
            timestamp=now,
        )

        self.store.save(inc)
        self._publish(IncidentManagementEvent.INCIDENT_REOPENED, inc.to_dict())

        exec_duration = time.time() - start_time
        return IncidentManagementResult(
            incident_id=inc.incident_id,
            title=inc.title,
            status=inc.status,
            severity=inc.severity,
            project=inc.project,
            environment=inc.environment,
            deployment_id=inc.deployment_id,
            release_version=inc.release_version,
            commit_hash=inc.commit_hash,
            impact=inc.impact,
            symptoms=inc.symptoms,
            timeline=inc.timeline,
            evidence=inc.evidence,
            suspected_causes=inc.suspected_causes,
            root_cause=inc.root_cause,
            root_cause_confidence=inc.root_cause_confidence,
            recommended_actions=inc.recovery_actions,
            verification_status="REOPENED",
            resolution_status="UNRESOLVED",
            execution_duration=exec_duration,
            execution_status="completed",
        )

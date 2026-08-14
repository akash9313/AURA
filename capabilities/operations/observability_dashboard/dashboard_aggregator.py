"""
observability_dashboard Dashboard Aggregator Subsystem.
Master aggregator combining project, deployment, release, incident, health, test, git, and alert views.
Computes system health score, prioritizes attention queue, constructs unified operational timeline, and tracks data freshness.
"""

import time
import uuid
from typing import Any, Dict, List, Optional

from capabilities.operations.observability_dashboard.alert_view import AlertViewAggregator
from capabilities.operations.observability_dashboard.configuration import ObservabilityDashboardConfig
from capabilities.operations.observability_dashboard.deployment_view import DeploymentViewAggregator
from capabilities.operations.observability_dashboard.git_view import GitViewAggregator
from capabilities.operations.observability_dashboard.health_view import HealthViewAggregator
from capabilities.operations.observability_dashboard.incident_view import IncidentViewAggregator
from capabilities.operations.observability_dashboard.models import (
    DashboardInputParams,
    ObservabilityDashboardResult,
)
from capabilities.operations.observability_dashboard.project_registry import ProjectRegistry
from capabilities.operations.observability_dashboard.release_view import ReleaseViewAggregator
from capabilities.operations.observability_dashboard.test_view import TestViewAggregator


class DashboardAggregator:
    """Master operational dashboard aggregator."""

    def __init__(self, config: Optional[ObservabilityDashboardConfig] = None):
        self.config = config or ObservabilityDashboardConfig()

    def aggregate(
        self,
        params: DashboardInputParams,
        subsystem_data: Optional[Dict[str, Any]] = None,
    ) -> ObservabilityDashboardResult:
        """
        Aggregates operational state into a structured ObservabilityDashboardResult.
        """
        now = time.time()
        dash_id = f"dash-{uuid.uuid4().hex[:8]}"

        sub_data = subsystem_data or {}
        freshness_threshold = params.freshness_threshold_seconds

        # 1. Project Overview & Metadata
        project_meta = ProjectRegistry.get_project_metadata(params.project_path)
        projects = sub_data.get("projects") or ([project_meta] if params.project_path else [])

        # 2. Subsystem Views
        deployments = DeploymentViewAggregator.get_deployments(
            project_path=params.project_path,
            freshness_threshold=freshness_threshold,
            provided_data=sub_data.get("deployments"),
        )

        releases = ReleaseViewAggregator.get_releases(
            project_path=params.project_path,
            freshness_threshold=freshness_threshold,
            provided_data=sub_data.get("releases"),
        )

        incidents = IncidentViewAggregator.get_incidents(
            project_path=params.project_path,
            freshness_threshold=freshness_threshold,
            provided_incidents=sub_data.get("incidents"),
        )

        health = HealthViewAggregator.get_health(
            project_path=params.project_path,
            freshness_threshold=freshness_threshold,
            provided_health=sub_data.get("health"),
        )

        tests = TestViewAggregator.get_test_status(
            project_path=params.project_path,
            freshness_threshold=freshness_threshold,
            provided_test_data=sub_data.get("tests"),
        )

        git_status = GitViewAggregator.get_git_status(
            project_path=params.project_path,
            freshness_threshold=freshness_threshold,
            provided_git_data=sub_data.get("git_status"),
        )

        alerts = AlertViewAggregator.get_active_alerts(
            freshness_threshold=freshness_threshold,
            provided_alerts=sub_data.get("alerts"),
        )

        monitors = sub_data.get("monitors") or []

        # 3. Environments Overview
        environments = sub_data.get("environments") or [
            {
                "environment": "production",
                "status": "HEALTHY" if not incidents else ("CRITICAL" if any(i.get("severity") in ("SEV-1", "SEV-2") and i.get("status") not in ("CLOSED", "RESOLVED") for i in incidents) else "DEGRADED"),
                "deployment_count": len(deployments),
                "active_incidents": sum(1 for i in incidents if i.get("status") not in ("CLOSED", "RESOLVED")),
            }
        ]

        # 4. System Health Score & Status Computation
        system_score, system_status = self._compute_system_score(
            incidents=incidents,
            monitors=monitors,
            health=health,
            tests=tests,
            git_status=git_status,
        )

        # 5. Attention Queue Generation
        attention_queue = self._build_attention_queue(
            incidents=incidents,
            deployments=deployments,
            health=health,
            tests=tests,
            git_status=git_status,
            monitors=monitors,
        )

        # 6. Unified Operational Timeline
        timeline = self._build_unified_timeline(
            deployments=deployments,
            releases=releases,
            incidents=incidents,
            subsystem_timeline=sub_data.get("timeline"),
        )

        # 7. Data Freshness Tracking
        data_freshness = {
            "overall": "STALE" if any(d.get("freshness") == "STALE" for d in deployments + releases + incidents) else "FRESH",
            "last_updated": now,
            "freshness_threshold_seconds": freshness_threshold,
        }

        return ObservabilityDashboardResult(
            dashboard_id=dash_id,
            scope=params.scope,
            query=params.query,
            projects=projects,
            environments=environments,
            deployments=deployments,
            releases=releases,
            incidents=incidents,
            monitors=monitors,
            health=health,
            tests=tests,
            git_status=git_status,
            alerts=alerts,
            attention_queue=attention_queue,
            timeline=timeline,
            system_status=system_status,
            system_score=system_score,
            data_freshness=data_freshness,
            generated_at=now,
            status="completed",
        )

    def _compute_system_score(
        self,
        incidents: List[Dict[str, Any]],
        monitors: List[Dict[str, Any]],
        health: Dict[str, Any],
        tests: Dict[str, Any],
        git_status: Dict[str, Any],
    ) -> tuple[float, str]:
        """
        Computes weighted system health score (0-100) based on subsystem results.
        """
        weights = self.config.system_score_weights

        # Production Incidents (40%)
        inc_score = 100.0
        active_incs = [i for i in incidents if i.get("status") not in ("CLOSED", "RESOLVED", "CANCELLED")]
        has_sev1 = False
        for inc in active_incs:
            sev = inc.get("severity", "SEV-3")
            if sev == "SEV-1":
                has_sev1 = True
                inc_score -= 100.0
            elif sev == "SEV-2":
                inc_score -= 60.0
            elif sev == "SEV-3":
                inc_score -= 25.0
            elif sev == "SEV-4":
                inc_score -= 10.0
        inc_score = max(0.0, inc_score)

        # Production Monitor (25%)
        mon_score = 100.0
        for mon in monitors:
            st = mon.get("current_status") or mon.get("status")
            if st in ("UNHEALTHY", "CRITICAL", "UNREACHABLE", "TIMEOUT"):
                mon_score -= 100.0
            elif st == "DEGRADED":
                mon_score -= 40.0
        mon_score = max(0.0, mon_score)

        # Project Health Check (15%)
        h_score = health.get("health_score", 100.0)

        # Tests (10%)
        t_score = 100.0
        if tests.get("status") == "FAILED" or tests.get("failed", 0) > 0:
            t_score = 0.0
        elif tests.get("status") == "NOT_RUN":
            t_score = 50.0

        # Git State (10%)
        g_score = 100.0
        if git_status.get("working_tree_state") == "DIRTY":
            g_score = 75.0

        total_score = (
            (inc_score * weights.get("production_incidents", 0.40)) +
            (mon_score * weights.get("production_monitor", 0.25)) +
            (h_score * weights.get("health_check", 0.15)) +
            (t_score * weights.get("test_suite", 0.10)) +
            (g_score * weights.get("git_state", 0.10))
        )

        if has_sev1:
            total_score = min(total_score, 35.0)

        total_score = max(0.0, min(100.0, total_score))

        if has_sev1 or total_score < 40.0:
            status = "CRITICAL"
        elif total_score >= 90.0:
            status = "HEALTHY"
        elif total_score >= 70.0:
            status = "DEGRADED"
        else:
            status = "UNHEALTHY"

        return total_score, status

    def _build_attention_queue(
        self,
        incidents: List[Dict[str, Any]],
        deployments: List[Dict[str, Any]],
        health: Dict[str, Any],
        tests: Dict[str, Any],
        git_status: Dict[str, Any],
        monitors: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """
        Builds a prioritized list of items requiring attention.
        """
        queue: List[Dict[str, Any]] = []

        # 1. Active Incidents (CRITICAL / HIGH)
        for inc in incidents:
            if inc.get("status") not in ("CLOSED", "RESOLVED", "CANCELLED"):
                sev = inc.get("severity", "SEV-3")
                prio = "CRITICAL" if sev in ("SEV-1", "SEV-2") else "MEDIUM"
                queue.append({
                    "priority": prio,
                    "severity": sev,
                    "source": "incident_management",
                    "title": f"Active Incident: {inc.get('title')}",
                    "reason": f"Active {sev} incident in {inc.get('environment')} requiring investigation.",
                    "evidence": [f"Status: {inc.get('status')}"],
                    "recommended_next_capability": "incident_management",
                })

        # 2. Failed Deployments (HIGH)
        for dep in deployments:
            if dep.get("status") in ("FAILED", "UNVERIFIED"):
                queue.append({
                    "priority": "HIGH",
                    "severity": "SEV-2",
                    "source": "deploy_project",
                    "title": f"Deployment Failure ({dep.get('deployment_id')})",
                    "reason": "Deployment verification failed or deployment encountered errors.",
                    "evidence": [f"Status: {dep.get('status')}"],
                    "recommended_next_capability": "release_recovery",
                })

        # 3. Unhealthy Production Monitors (HIGH)
        for mon in monitors:
            st = mon.get("current_status") or mon.get("status")
            if st in ("UNHEALTHY", "UNREACHABLE", "TIMEOUT"):
                queue.append({
                    "priority": "HIGH",
                    "severity": "SEV-2",
                    "source": "production_monitor",
                    "title": f"Production Monitor Failure ({mon.get('target_url')})",
                    "reason": f"Endpoint health check returned {st}.",
                    "evidence": [f"Status: {st}"],
                    "recommended_next_capability": "production_monitor",
                })

        # 4. Critical Health Check Findings (HIGH)
        for find in health.get("critical_findings", []):
            queue.append({
                "priority": "HIGH",
                "severity": "SEV-3",
                "source": "project_health_check",
                "title": f"Health Finding: {find}",
                "reason": "Critical finding detected during project health check.",
                "evidence": [find],
                "recommended_next_capability": "debug_project",
            })

        # 5. Failed Unit Tests (MEDIUM)
        if tests.get("failed", 0) > 0:
            queue.append({
                "priority": "MEDIUM",
                "severity": "SEV-3",
                "source": "run_project_tests",
                "title": f"{tests.get('failed')} Unit Test(s) Failing",
                "reason": "Test suite execution returned failure results.",
                "evidence": [f"Failed: {tests.get('failed')}"],
                "recommended_next_capability": "run_project_tests",
            })

        # 6. Dirty Git Working Tree (LOW)
        if git_status.get("working_tree_state") == "DIRTY":
            queue.append({
                "priority": "LOW",
                "severity": "SEV-4",
                "source": "analyze_git_changes",
                "title": "Uncommitted Git Changes",
                "reason": f"{git_status.get('uncommitted_changes_count', 1)} uncommitted file modification(s) present.",
                "evidence": ["Working tree dirty."],
                "recommended_next_capability": "git_commit_changes",
            })

        # Sort queue by Priority (CRITICAL > HIGH > MEDIUM > LOW)
        prio_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
        queue.sort(key=lambda x: prio_order.get(x["priority"], 99))

        return queue[:self.config.max_attention_items]

    def _build_unified_timeline(
        self,
        deployments: List[Dict[str, Any]],
        releases: List[Dict[str, Any]],
        incidents: List[Dict[str, Any]],
        subsystem_timeline: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Constructs a unified chronological operational timeline across subsystems.
        """
        timeline: List[Dict[str, Any]] = []

        if subsystem_timeline:
            for item in subsystem_timeline:
                timeline.append({
                    "timestamp": item.get("timestamp", time.time()),
                    "formatted_time": time.strftime("%H:%M:%S", time.localtime(item.get("timestamp", time.time()))),
                    "event_type": item.get("event_type") or item.get("type", "EVENT"),
                    "summary": item.get("summary") or item.get("message", ""),
                    "source": item.get("source", "subsystem"),
                    "relationship": item.get("relationship", "DIRECT_REFERENCE"),
                })

        for dep in deployments:
            ts = dep.get("created_time") or dep.get("timestamp") or time.time()
            timeline.append({
                "timestamp": ts,
                "formatted_time": time.strftime("%H:%M:%S", time.localtime(ts)),
                "event_type": "DEPLOYMENT_READY" if dep.get("status") == "READY" else "DEPLOYMENT_STARTED",
                "summary": f"Deployment '{dep.get('deployment_id')}' in {dep.get('environment')}.",
                "source": "deploy_project",
                "relationship": "DIRECT_REFERENCE",
            })

        for rel in releases:
            ts = rel.get("timestamp") or time.time()
            timeline.append({
                "timestamp": ts,
                "formatted_time": time.strftime("%H:%M:%S", time.localtime(ts)),
                "event_type": "RELEASE_PUBLISHED",
                "summary": f"Release '{rel.get('release_version')}' published.",
                "source": "publish_release",
                "relationship": "DIRECT_REFERENCE",
            })

        for inc in incidents:
            ts = inc.get("first_seen") or time.time()
            timeline.append({
                "timestamp": ts,
                "formatted_time": time.strftime("%H:%M:%S", time.localtime(ts)),
                "event_type": "INCIDENT_CREATED",
                "summary": f"Incident {inc.get('severity')} created: {inc.get('title')}.",
                "source": "incident_management",
                "relationship": "TEMPORAL_CORRELATION" if inc.get("affected_deployment") else "DIRECT_REFERENCE",
            })

        timeline.sort(key=lambda x: x["timestamp"])
        return timeline[:self.config.max_timeline_items]

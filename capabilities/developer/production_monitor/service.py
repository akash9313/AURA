"""
production_monitor Service Implementation.
Master orchestrator for production health monitoring, HTTP probes, failure detection, alert notification, temporal deployment correlation, and structured recovery recommendations.
"""

import asyncio
import logging
import os
import subprocess
import time
import uuid
from typing import Any, Dict, List, Optional

from capabilities.developer.production_monitor.alert_manager import AlertManager
from capabilities.developer.production_monitor.configuration import ProductionMonitorConfig
from capabilities.developer.production_monitor.events import ProductionMonitorEvent
from capabilities.developer.production_monitor.health_checker import HealthChecker
from capabilities.developer.production_monitor.http_monitor import HTTPMonitor
from capabilities.developer.production_monitor.incident_detector import IncidentDetector
from capabilities.developer.production_monitor.models import (
    ProductionMonitorInputParams,
    ProductionMonitorResult,
)
from capabilities.developer.production_monitor.provider import MonitoringProvider

logger = logging.getLogger("AURA.ProductionMonitor.Service")


class ProductionMonitorService:
    """Service layer for production monitoring capability."""

    def __init__(
        self,
        bus: Optional[Any] = None,
        config: Optional[ProductionMonitorConfig] = None,
        provider: Optional[MonitoringProvider] = None,
    ):
        self.bus = bus
        self.config = config or ProductionMonitorConfig()
        self.provider = provider or HTTPMonitor(self.config)

    def _resolve_target_url(self, params: ProductionMonitorInputParams) -> str:
        """Resolves target monitor URL from input params or project environment."""
        if params.deployment_url:
            url = params.deployment_url
            if not url.startswith(("http://", "https://")):
                url = f"http://{url}"
            return url

        if params.health_endpoint:
            url = params.health_endpoint
            if not url.startswith(("http://", "https://")):
                url = f"http://{url}"
            return url

        if params.project_path and os.path.exists(params.project_path):
            # Check for deployment metadata file
            meta_path = os.path.join(params.project_path, ".aura", "deployment.json")
            if os.path.exists(meta_path):
                try:
                    import json
                    with open(meta_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        url = data.get("deployment_url") or data.get("url")
                        if url:
                            if not url.startswith(("http://", "https://")):
                                url = f"http://{url}"
                            return url
                except Exception:
                    pass

        raise ValueError("Target deployment_url or health_endpoint must be provided or resolvable.")

    def _resolve_project_name(self, params: ProductionMonitorInputParams) -> str:
        """Extracts project name from project_path or deployment URL."""
        if params.project_path:
            return os.path.basename(os.path.normpath(params.project_path))
        if params.deployment_url:
            from urllib.parse import urlparse
            return urlparse(params.deployment_url).netloc or "production_target"
        return "production_target"

    def _check_temporal_correlation(
        self,
        project_path: Optional[str],
        deployment_id: Optional[str],
        incident_start_time: float,
    ) -> Optional[Dict[str, Any]]:
        """
        Checks for recent deployment or Git commits correlates to incident timing.
        """
        recent_commit_hash = None
        recent_commit_msg = None
        time_diff = None

        if project_path and os.path.exists(os.path.join(project_path, ".git")):
            try:
                res = subprocess.run(
                    ["git", "log", "-1", "--format=%H|%s|%ct"],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if res.returncode == 0 and res.stdout.strip():
                    parts = res.stdout.strip().split("|")
                    if len(parts) >= 3:
                        recent_commit_hash = parts[0]
                        recent_commit_msg = parts[1]
                        commit_time = float(parts[2])
                        time_diff = incident_start_time - commit_time

            except Exception:
                pass

        if time_diff is not None and time_diff >= 0 and time_diff <= 1800:  # Within 30 mins
            return {
                "correlated": True,
                "deployment_id": deployment_id,
                "recent_commit": recent_commit_hash,
                "commit_message": recent_commit_msg,
                "time_since_deployment_seconds": round(time_diff, 1),
                "summary": f"Incident occurred within {round(time_diff / 60.0, 1)} minutes of commit '{recent_commit_hash[:7] if recent_commit_hash else ''}'",
            }

        if deployment_id:
            return {
                "correlated": True,
                "deployment_id": deployment_id,
                "recent_commit": recent_commit_hash,
                "commit_message": recent_commit_msg,
                "summary": f"Incident correlated with deployment '{deployment_id}'",
            }

        return None

    def _generate_recovery_recommendation(
        self,
        current_status: str,
        active_incident: Optional[Dict[str, Any]],
        deployment_id: Optional[str],
        temporal_corr: Optional[Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        """
        Generates structured recommendation for recovery actions without executing them automatically.
        """
        if current_status in ("HEALTHY", "IN_MAINTENANCE") and not active_incident:
            return None

        strategy = "ROLLBACK_DEPLOYMENT" if deployment_id else "CREATE_REVERT_COMMIT"
        reason = active_incident.get("trigger_reason") if active_incident else f"Status is {current_status}"

        summary = f"Production endpoint status is {current_status}. Issue details: {reason}."
        if temporal_corr and temporal_corr.get("summary"):
            summary += f" ({temporal_corr['summary']})"

        return {
            "recommended_capability": "release_recovery",
            "target_deployment_id": deployment_id,
            "recommended_strategy": strategy,
            "rationale": summary,
            "automatic_execution": False,  # Non-destructive: manual or explicit separate invocation required
            "message": "Production health problem detected. Execute 'release_recovery' capability to perform controlled recovery.",
        }

    async def execute(self, params: ProductionMonitorInputParams) -> ProductionMonitorResult:
        """
        Executes production monitoring capability.
        """
        start_time = time.time()
        monitor_id = f"mon-{uuid.uuid4().hex[:8]}"

        alert_mgr = AlertManager(self.bus)
        detector = IncidentDetector(
            failure_threshold=params.failure_threshold,
            consecutive_recovery_checks=self.config.consecutive_recovery_checks,
        )

        if self.bus and hasattr(self.bus, "publish"):
            self.bus.publish(
                ProductionMonitorEvent.CAPABILITY_STARTED.value,
                {
                    "monitor_id": monitor_id,
                    "mode": params.monitoring_mode,
                    "environment": params.environment,
                },
            )

        try:
            target_url = self._resolve_target_url(params)
            project_name = self._resolve_project_name(params)

            # Handle Maintenance Window
            if params.in_maintenance_window:
                exec_duration = time.time() - start_time
                res = ProductionMonitorResult(
                    monitor_id=monitor_id,
                    project_name=project_name,
                    target_url=target_url,
                    environment=params.environment,
                    deployment_id=params.deployment_id,
                    monitoring_mode=params.monitoring_mode,
                    checks_performed=0,
                    healthy_checks=0,
                    failed_checks=0,
                    current_status="IN_MAINTENANCE",
                    execution_duration=exec_duration,
                    status="completed",
                )
                if self.bus and hasattr(self.bus, "publish"):
                    self.bus.publish(
                        ProductionMonitorEvent.CAPABILITY_COMPLETED.value,
                        res.to_dict(),
                    )
                return res

            check_history: List[Dict[str, Any]] = []
            latencies: List[float] = []

            is_continuous = params.monitoring_mode == "CONTINUOUS"
            loop_duration = params.duration if is_continuous else params.timeout
            interval = params.interval if is_continuous else 0.0

            end_loop_time = start_time + max(loop_duration, 0.1)
            first_run = True

            while True:
                probe_res = self.provider.probe(
                    url=target_url,
                    timeout=params.timeout,
                    headers=params.headers,
                )

                check_eval = HealthChecker.evaluate_probe(
                    probe=probe_res,
                    expected_status_codes=params.expected_status_codes,
                    latency_threshold=params.latency_threshold,
                    expected_content=params.expected_content,
                )

                latencies.append(probe_res.latency_ms)
                check_history.append(check_eval)
                alert_mgr.notify_probe(check_eval)

                # Process probe check with incident detector
                detector_res = detector.process_check(check_eval)

                # Broadcast notifications if events occurred
                if detector_res["incident_triggered"] and detector_res["active_incident"]:
                    alert_mgr.notify_incident_detected(detector_res["active_incident"], target_url)
                elif check_eval["status"] == "DEGRADED":
                    alert_mgr.notify_degraded(target_url, probe_res.latency_ms, check_eval["details"])

                if detector_res["incident_resolved"]:
                    alert_mgr.notify_incident_resolved(
                        incident_id="active",
                        target_url=target_url,
                        duration=0.0,
                    )

                if not is_continuous:
                    break

                if time.time() + interval >= end_loop_time:
                    break

                await asyncio.sleep(interval)

            checks_performed = len(check_history)
            healthy_checks = sum(1 for c in check_history if c["status"] == "HEALTHY")
            failed_checks = checks_performed - healthy_checks
            avg_latency = sum(latencies) / len(latencies) if latencies else 0.0
            max_latency = max(latencies) if latencies else 0.0

            # Determine overall current status
            latest_check = check_history[-1] if check_history else {}
            current_status = latest_check.get("status", "UNKNOWN")

            # Check temporal correlation if incident is active or endpoint is unhealthy
            temporal_corr: Optional[Dict[str, Any]] = None
            if detector.active_incident or current_status in ("UNHEALTHY", "TIMEOUT", "UNREACHABLE"):
                inc_start = detector.active_incident["start_time"] if detector.active_incident else start_time
                temporal_corr = self._check_temporal_correlation(
                    project_path=params.project_path,
                    deployment_id=params.deployment_id,
                    incident_start_time=inc_start,
                )
                if temporal_corr:
                    alert_mgr.notify_temporal_correlation(temporal_corr)

            # Generate recovery recommendation
            recovery_rec = self._generate_recovery_recommendation(
                current_status=current_status,
                active_incident=detector.active_incident,
                deployment_id=params.deployment_id,
                temporal_corr=temporal_corr,
            )

            if recovery_rec:
                alert_mgr.notify_recovery_recommended(recovery_rec)

            exec_duration = time.time() - start_time

            res = ProductionMonitorResult(
                monitor_id=monitor_id,
                project_name=project_name,
                target_url=target_url,
                environment=params.environment,
                deployment_id=params.deployment_id,
                monitoring_mode=params.monitoring_mode,
                checks_performed=checks_performed,
                healthy_checks=healthy_checks,
                failed_checks=failed_checks,
                average_latency=avg_latency,
                maximum_latency=max_latency,
                current_status=current_status,
                incidents=detector.incident_history,
                active_incident=detector.active_incident,
                recovery_status=detector_res.get("recovery_status", "NONE"),
                recovery_recommendation=recovery_rec,
                check_history=check_history,
                temporal_correlation=temporal_corr,
                execution_duration=exec_duration,
                status="completed",
            )

            if self.bus and hasattr(self.bus, "publish"):
                self.bus.publish(
                    ProductionMonitorEvent.CAPABILITY_COMPLETED.value,
                    res.to_dict(),
                )

            return res

        except Exception as e:
            exec_duration = time.time() - start_time
            logger.error(f"production_monitor capability failed: {e}", exc_info=True)
            res = ProductionMonitorResult(
                monitor_id=monitor_id,
                monitoring_mode=params.monitoring_mode,
                execution_duration=exec_duration,
                status="failed",
                error=str(e),
            )
            if self.bus and hasattr(self.bus, "publish"):
                self.bus.publish(
                    ProductionMonitorEvent.CAPABILITY_FAILED.value,
                    {"monitor_id": monitor_id, "error": str(e)},
                )
            return res

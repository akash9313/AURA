"""
production_monitor Capability Unit, Integration, Health Check, Incident Detection, Alerting, Sensitive Data Redaction, Continuous Mode, and End-to-End Mission Test Suite.
Tests ProductionMonitorCapability, ProductionMonitorService, HTTPMonitor, HealthChecker, IncidentDetector, and AlertManager.
"""

import asyncio
import os
import shutil
import tempfile
import time
import unittest
from unittest.mock import MagicMock

from capabilities.developer.production_monitor.capability import ProductionMonitorCapability
from capabilities.developer.production_monitor.configuration import ProductionMonitorConfig
from capabilities.developer.production_monitor.events import ProductionMonitorEvent
from capabilities.developer.production_monitor.health_checker import HealthChecker
from capabilities.developer.production_monitor.http_monitor import HTTPMonitor
from capabilities.developer.production_monitor.incident_detector import IncidentDetector
from capabilities.developer.production_monitor.models import ProductionMonitorResult
from capabilities.developer.production_monitor.provider import MonitoringProvider, ProbeResult


class MockProvider(MonitoringProvider):
    """Mock monitoring provider for deterministic test assertions."""

    def __init__(self, probe_responses=None):
        self.probe_responses = probe_responses or []
        self.call_count = 0

    def probe(self, url: str, timeout: float = 5.0, headers=None) -> ProbeResult:
        if self.probe_responses:
            idx = min(self.call_count, len(self.probe_responses) - 1)
            res = self.probe_responses[idx]
        else:
            res = ProbeResult(url=url, status_code=200, latency_ms=50.0, body="OK")

        self.call_count += 1
        return res


class TestProductionMonitor(unittest.TestCase):
    """Test suite for production_monitor capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = ProductionMonitorConfig()

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_one_time_healthy_check(self):
        """Test standard ONE_TIME health check returning 200 OK."""
        mock_provider = MockProvider([
            ProbeResult(url="http://example.com/health", status_code=200, latency_ms=120.0, body="OK")
        ])
        capability = ProductionMonitorCapability(bus=self.bus, config=self.config, provider=mock_provider)

        res: ProductionMonitorResult = asyncio.run(capability.execute({
            "deployment_url": "http://example.com/health",
            "monitoring_mode": "ONE_TIME",
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.current_status, "HEALTHY")
        self.assertEqual(res.checks_performed, 1)
        self.assertEqual(res.healthy_checks, 1)
        self.assertEqual(res.failed_checks, 0)
        self.assertEqual(res.average_latency, 120.0)
        self.assertIsNone(res.active_incident)

    def test_degraded_latency_threshold(self):
        """Test probe returning 200 OK but exceeding latency threshold (DEGRADED)."""
        mock_provider = MockProvider([
            ProbeResult(url="http://example.com/health", status_code=200, latency_ms=3500.0, body="OK")
        ])
        capability = ProductionMonitorCapability(bus=self.bus, config=self.config, provider=mock_provider)

        res: ProductionMonitorResult = asyncio.run(capability.execute({
            "deployment_url": "http://example.com/health",
            "latency_threshold": 2000.0,
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.current_status, "DEGRADED")
        self.assertEqual(res.checks_performed, 1)

        # Check EventBus health_degraded notification
        published_events = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("health_degraded", published_events)

    def test_incident_detection_and_threshold(self):
        """Test consecutive 500 errors breaching failure threshold and triggering critical incident."""
        mock_provider = MockProvider([
            ProbeResult(url="http://example.com/api", status_code=500, latency_ms=200.0, error="HTTP 500"),
            ProbeResult(url="http://example.com/api", status_code=500, latency_ms=210.0, error="HTTP 500"),
            ProbeResult(url="http://example.com/api", status_code=500, latency_ms=190.0, error="HTTP 500"),
        ])
        capability = ProductionMonitorCapability(bus=self.bus, config=self.config, provider=mock_provider)

        res: ProductionMonitorResult = asyncio.run(capability.execute({
            "deployment_url": "http://example.com/api",
            "monitoring_mode": "CONTINUOUS",
            "interval": 0.01,
            "duration": 0.05,
            "failure_threshold": 3,
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.current_status, "UNHEALTHY")
        self.assertGreaterEqual(res.failed_checks, 3)
        self.assertIsNotNone(res.active_incident)
        self.assertEqual(res.recovery_status, "INCIDENT_ACTIVE")

        # Verify incident recommendation is structured
        self.assertIsNotNone(res.recovery_recommendation)
        self.assertEqual(res.recovery_recommendation["recommended_capability"], "release_recovery")
        self.assertFalse(res.recovery_recommendation["automatic_execution"])

        published_events = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("incident_detected", published_events)
        self.assertIn("recovery_recommended", published_events)

    def test_incident_recovery_detection(self):
        """Test incident resolution when 2 consecutive healthy checks follow failure."""
        mock_provider = MockProvider([
            ProbeResult(url="http://example.com", status_code=503, latency_ms=100.0),
            ProbeResult(url="http://example.com", status_code=503, latency_ms=100.0),
            ProbeResult(url="http://example.com", status_code=503, latency_ms=100.0),  # Incident triggers
            ProbeResult(url="http://example.com", status_code=200, latency_ms=50.0),   # Healthy 1
            ProbeResult(url="http://example.com", status_code=200, latency_ms=50.0),   # Healthy 2 -> Resolved
        ])
        capability = ProductionMonitorCapability(bus=self.bus, config=self.config, provider=mock_provider)

        res: ProductionMonitorResult = asyncio.run(capability.execute({
            "deployment_url": "http://example.com",
            "monitoring_mode": "CONTINUOUS",
            "interval": 0.01,
            "duration": 0.08,
            "failure_threshold": 3,
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.current_status, "HEALTHY")
        self.assertEqual(res.recovery_status, "INCIDENT_RECOVERED")
        self.assertIsNone(res.active_incident)
        self.assertEqual(len(res.incidents), 1)
        self.assertEqual(res.incidents[0]["status"], "RESOLVED")

    def test_secret_token_redaction(self):
        """Test HTTPMonitor redacts authorization tokens and secret keys."""
        monitor = HTTPMonitor()
        raw_text = "Headers: Authorization: Bearer secret_token_12345, api_key=super_secret_key"
        redacted = monitor.redact_secrets(raw_text)

        self.assertNotIn("secret_token_12345", redacted)
        self.assertNotIn("super_secret_key", redacted)
        self.assertIn("[REDACTED]", redacted)

    def test_maintenance_window(self):
        """Test maintenance window skips incident alerting and sets IN_MAINTENANCE status."""
        capability = ProductionMonitorCapability(bus=self.bus, config=self.config)

        res: ProductionMonitorResult = asyncio.run(capability.execute({
            "deployment_url": "http://example.com",
            "in_maintenance_window": True,
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.current_status, "IN_MAINTENANCE")
        self.assertEqual(res.checks_performed, 0)
        self.assertIsNone(res.recovery_recommendation)

    def test_end_to_end_production_monitor_mission(self):
        """
        Test complete end-to-end production monitoring mission:
        Target URL resolution -> Probes executed -> Degraded & Incident threshold breached -> Deployment temporal correlation -> Event notifications -> Structured recovery recommendation generated -> Non-destructive output.
        """
        mock_provider = MockProvider([
            ProbeResult(url="http://app.production.internal/health", status_code=500, latency_ms=150.0, error="HTTP 500 Server Error"),
            ProbeResult(url="http://app.production.internal/health", status_code=500, latency_ms=160.0, error="HTTP 500 Server Error"),
        ])
        capability = ProductionMonitorCapability(bus=self.bus, config=self.config, provider=mock_provider)

        res: ProductionMonitorResult = asyncio.run(capability.execute({
            "deployment_url": "http://app.production.internal/health",
            "deployment_id": "dep-998877",
            "environment": "production",
            "monitoring_mode": "CONTINUOUS",
            "interval": 0.01,
            "duration": 0.05,
            "failure_threshold": 2,
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.target_url, "http://app.production.internal/health")
        self.assertEqual(res.environment, "production")
        self.assertEqual(res.deployment_id, "dep-998877")
        self.assertEqual(res.current_status, "UNHEALTHY")
        self.assertIsNotNone(res.active_incident)

        # Check recovery recommendation
        rec = res.recovery_recommendation
        self.assertIsNotNone(rec)
        self.assertEqual(rec["recommended_capability"], "release_recovery")
        self.assertEqual(rec["target_deployment_id"], "dep-998877")
        self.assertEqual(rec["recommended_strategy"], "ROLLBACK_DEPLOYMENT")
        self.assertFalse(rec["automatic_execution"])

        # Check EventBus workflow event sequence
        published_events = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published_events)
        self.assertIn("health_check_probe", published_events)
        self.assertIn("incident_detected", published_events)
        self.assertIn("temporal_correlation_detected", published_events)
        self.assertIn("recovery_recommended", published_events)
        self.assertIn("capability_completed", published_events)


if __name__ == "__main__":
    unittest.main()

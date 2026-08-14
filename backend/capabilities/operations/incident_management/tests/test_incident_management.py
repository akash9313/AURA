"""
incident_management Capability Unit, Integration, Deduplication, Escalation, Secret Redaction, Resolution Verification, and End-to-End Mission Test Suite.
Tests IncidentManagementCapability, IncidentManagementService, IncidentStore, IncidentDetector, EvidenceCollector, CorrelationEngine, SeverityEngine, InvestigationEngine, RecoveryAdvisor, and ResolutionVerifier.
"""

import asyncio
import os
import shutil
import tempfile
import time
import unittest
from unittest.mock import MagicMock

from capabilities.operations.incident_management.capability import IncidentManagementCapability
from capabilities.operations.incident_management.configuration import IncidentManagementConfig
from capabilities.operations.incident_management.events import IncidentManagementEvent
from capabilities.operations.incident_management.evidence_collector import EvidenceCollector
from capabilities.operations.incident_management.incident_detector import IncidentDetector
from capabilities.operations.incident_management.incident_store import IncidentStore
from capabilities.operations.incident_management.models import IncidentManagementResult, IncidentModel
from capabilities.operations.incident_management.severity_engine import SeverityEngine


class TestIncidentManagement(unittest.TestCase):
    """Test suite for incident_management capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = IncidentManagementConfig()
        self.store = IncidentStore(self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_create_and_get_incident(self):
        """Test CREATE_INCIDENT and GET_INCIDENT operations."""
        capability = IncidentManagementCapability(bus=self.bus, config=self.config)

        res: IncidentManagementResult = asyncio.run(capability.execute({
            "operation": "CREATE_INCIDENT",
            "project_path": self.temp_dir,
            "title": "Production Outage in Payments API",
            "environment": "production",
            "severity": "SEV-1",
            "affected_endpoints": ["/api/v1/checkout"],
            "affected_services": ["payment-service"],
            "symptoms": ["HTTP 500 Server Errors"],
            "deployment_id": "dep-100200",
        }))

        self.assertEqual(res.status, "INVESTIGATING")
        self.assertEqual(res.severity, "SEV-1")
        self.assertEqual(res.environment, "production")
        self.assertIsNotNone(res.incident_id)
        self.assertTrue(len(res.timeline) > 0)

        # Retrieve created incident via GET_INCIDENT
        get_res: IncidentManagementResult = asyncio.run(capability.execute({
            "operation": "GET_INCIDENT",
            "incident_id": res.incident_id,
            "project_path": self.temp_dir,
        }))

        self.assertEqual(get_res.incident_id, res.incident_id)
        self.assertEqual(get_res.title, "Production Outage in Payments API")
        self.assertEqual(get_res.severity, "SEV-1")

    def test_incident_fingerprint_deduplication(self):
        """Test active incident deduplication with identical project/env/service/endpoint."""
        capability = IncidentManagementCapability(bus=self.bus, config=self.config)

        # First incident report
        res1: IncidentManagementResult = asyncio.run(capability.execute({
            "operation": "CREATE_INCIDENT",
            "project_path": self.temp_dir,
            "environment": "production",
            "affected_endpoints": ["/api/v1/orders"],
            "affected_services": ["order-service"],
            "symptoms": ["High Latency"],
            "deployment_id": "dep-300",
        }))

        inc_id1 = res1.incident_id

        # Second incident report with same fingerprint
        res2: IncidentManagementResult = asyncio.run(capability.execute({
            "operation": "CREATE_INCIDENT",
            "project_path": self.temp_dir,
            "environment": "production",
            "affected_endpoints": ["/api/v1/orders"],
            "affected_services": ["order-service"],
            "symptoms": ["Timeout Errors"],
            "deployment_id": "dep-300",
        }))

        # Deduplication must return the SAME incident ID rather than a new duplicate
        self.assertEqual(res2.incident_id, inc_id1)
        self.assertIn("Timeout Errors", res2.symptoms)

    def test_severity_evaluation_and_escalation(self):
        """Test multi-dimensional severity calculation and escalation."""
        sev = SeverityEngine.evaluate(
            environment="production",
            symptoms=["outage", "500 server crash"],
            affected_endpoints=["/checkout"],
        )
        self.assertEqual(sev, "SEV-1")

        escalated = SeverityEngine.escalate("SEV-3")
        self.assertEqual(escalated, "SEV-2")

        escalated2 = SeverityEngine.escalate("SEV-2")
        self.assertEqual(escalated2, "SEV-1")

    def test_secret_token_redaction(self):
        """Test EvidenceCollector redacts sensitive passwords, tokens, keys, and cookies."""
        collector = EvidenceCollector()
        raw_evidence = {
            "source": "http_probe",
            "headers": {
                "Authorization": "Bearer secret_jwt_token_xyz999",
                "Cookie": "session_id=super_secret_cookie_value",
            },
            "environment": {
                "API_KEY": "sk_live_1234567890secretkey",
                "PASSWORD": "db_password_password123",
            },
            "body": "user_id=123&api_key=my_secret_api_key",
        }

        sanitized = collector.redact_secrets(raw_evidence)

        self.assertNotIn("secret_jwt_token_xyz999", str(sanitized))
        self.assertNotIn("super_secret_cookie_value", str(sanitized))
        self.assertNotIn("sk_live_1234567890secretkey", str(sanitized))
        self.assertNotIn("db_password_password123", str(sanitized))
        self.assertIn("[REDACTED]", str(sanitized))

    def test_acknowledge_incident(self):
        """Test ACKNOWLEDGE_INCIDENT records user/timestamp without marking resolved."""
        capability = IncidentManagementCapability(bus=self.bus, config=self.config)

        res: IncidentManagementResult = asyncio.run(capability.execute({
            "operation": "CREATE_INCIDENT",
            "project_path": self.temp_dir,
            "title": "Staging DB Connection Issue",
            "environment": "staging",
        }))

        ack_res: IncidentManagementResult = asyncio.run(capability.execute({
            "operation": "ACKNOWLEDGE_INCIDENT",
            "incident_id": res.incident_id,
            "acknowledged_by": "OnCallEngineers",
            "acknowledge_reason": "Investigating replica latency",
            "project_path": self.temp_dir,
        }))

        self.assertEqual(ack_res.status, "ACKNOWLEDGED")

    def test_resolve_close_and_reopen_incident(self):
        """Test RESOLVE_INCIDENT, CLOSE_INCIDENT, and REOPEN_INCIDENT workflow."""
        capability = IncidentManagementCapability(bus=self.bus, config=self.config)

        # 1. Create
        res: IncidentManagementResult = asyncio.run(capability.execute({
            "operation": "CREATE_INCIDENT",
            "project_path": self.temp_dir,
            "title": "Auth Service Latency Spike",
        }))
        inc_id = res.incident_id

        # 2. Resolve
        resolve_res: IncidentManagementResult = asyncio.run(capability.execute({
            "operation": "RESOLVE_INCIDENT",
            "incident_id": inc_id,
            "manual_override": True,
            "project_path": self.temp_dir,
        }))
        self.assertEqual(resolve_res.status, "RESOLVED")

        # 3. Close
        close_res: IncidentManagementResult = asyncio.run(capability.execute({
            "operation": "CLOSE_INCIDENT",
            "incident_id": inc_id,
            "close_reason": "Verified fix deployed and metrics stable.",
            "project_path": self.temp_dir,
        }))
        self.assertEqual(close_res.status, "CLOSED")

        # 4. Reopen
        reopen_res: IncidentManagementResult = asyncio.run(capability.execute({
            "operation": "REOPEN_INCIDENT",
            "incident_id": inc_id,
            "reopen_reason": "Symptoms recurred after 20 minutes.",
            "project_path": self.temp_dir,
        }))
        self.assertEqual(reopen_res.status, "REOPENED")

    def test_end_to_end_incident_management_mission(self):
        """
        Test complete end-to-end incident management mission:
        Deployment v1.4.0 -> Production monitor detects 500 errors -> Incident created -> Investigated -> Correlated with deployment -> Non-destructive recovery recommended -> Health restored -> Resolution verified -> Incident CLOSED.
        """
        capability = IncidentManagementCapability(bus=self.bus, config=self.config)

        # Step 1: Create incident from production failure signal
        create_res: IncidentManagementResult = asyncio.run(capability.execute({
            "operation": "CREATE_INCIDENT",
            "project_path": self.temp_dir,
            "deployment_id": "dep-v1.4.0",
            "release_version": "v1.4.0",
            "environment": "production",
            "affected_endpoints": ["/api/checkout"],
            "affected_services": ["checkout-service"],
            "symptoms": ["HTTP 500 Internal Server Error"],
            "evidence_payload": {
                "source": "production_monitor",
                "checks_performed": 10,
                "failed_checks": 10,
                "healthy_checks": 0,
                "average_latency": 180.0,
                "error": "HTTP Error 500: Internal Server Error",
            },
        }))

        inc_id = create_res.incident_id
        self.assertEqual(create_res.status, "INVESTIGATING")
        self.assertEqual(create_res.deployment_id, "dep-v1.4.0")
        self.assertIsNotNone(create_res.root_cause)

        # Verify non-destructive recovery recommendation generated
        self.assertTrue(len(create_res.recommended_actions) > 0)
        rec = create_res.recommended_actions[0]
        self.assertEqual(rec["target_capability"], "release_recovery")
        self.assertFalse(rec["automatic_execution"])

        # Step 2: Acknowledge incident
        asyncio.run(capability.execute({
            "operation": "ACKNOWLEDGE_INCIDENT",
            "incident_id": inc_id,
            "acknowledged_by": "SRE-OnCall",
            "project_path": self.temp_dir,
        }))

        # Step 3: Simulate health probe recovery and resolve incident
        resolve_res: IncidentManagementResult = asyncio.run(capability.execute({
            "operation": "RESOLVE_INCIDENT",
            "incident_id": inc_id,
            "project_path": self.temp_dir,
            "evidence_payload": {
                "source": "production_monitor",
                "current_status": "HEALTHY",
                "checks_performed": 5,
                "failed_checks": 0,
                "healthy_checks": 5,
            },
        }))

        self.assertEqual(resolve_res.status, "RESOLVED")
        self.assertEqual(resolve_res.verification_status, "VERIFIED_RESOLVED")

        # Step 4: Finalize and Close incident
        close_res: IncidentManagementResult = asyncio.run(capability.execute({
            "operation": "CLOSE_INCIDENT",
            "incident_id": inc_id,
            "close_reason": "Post-recovery verification passed.",
            "project_path": self.temp_dir,
        }))

        self.assertEqual(close_res.status, "CLOSED")

        # Check EventBus workflow sequence
        published_events = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published_events)
        self.assertIn("incident_detected", published_events)
        self.assertIn("incident_created", published_events)
        self.assertIn("incident_investigation_started", published_events)
        self.assertIn("incident_evidence_collected", published_events)
        self.assertIn("incident_recovery_recommended", published_events)
        self.assertIn("incident_acknowledged", published_events)
        self.assertIn("incident_resolution_started", published_events)
        self.assertIn("incident_resolution_verified", published_events)
        self.assertIn("incident_resolved", published_events)
        self.assertIn("incident_closed", published_events)
        self.assertIn("capability_completed", published_events)


if __name__ == "__main__":
    unittest.main()

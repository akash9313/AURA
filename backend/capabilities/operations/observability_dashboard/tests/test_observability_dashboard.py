"""
observability_dashboard Capability Unit, Integration, Freshness, Attention Queue, and End-to-End Mission Test Suite.
Tests ObservabilityDashboardCapability, ObservabilityDashboardService, ProjectRegistry, DashboardAggregator,
and View Aggregators across healthy, unhealthy, multi-project, active incident, failed deployment, stale data, and E2E mission scenarios.
"""

import asyncio
import os
import shutil
import tempfile
import time
import unittest
from unittest.mock import MagicMock

from capabilities.operations.observability_dashboard.capability import ObservabilityDashboardCapability
from capabilities.operations.observability_dashboard.configuration import ObservabilityDashboardConfig
from capabilities.operations.observability_dashboard.dashboard_aggregator import DashboardAggregator
from capabilities.operations.observability_dashboard.events import ObservabilityDashboardEvent
from capabilities.operations.observability_dashboard.models import (
    DashboardInputParams,
    ObservabilityDashboardResult,
)


class TestObservabilityDashboard(unittest.TestCase):
    """Test suite for observability_dashboard capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = ObservabilityDashboardConfig()

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_get_overview_healthy_project(self):
        """Test GET_OVERVIEW on a healthy single project workspace."""
        capability = ObservabilityDashboardCapability(bus=self.bus, config=self.config)

        res: ObservabilityDashboardResult = asyncio.run(capability.execute({
            "operation": "GET_OVERVIEW",
            "project_path": self.temp_dir,
        }))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.system_status, "HEALTHY")
        self.assertGreaterEqual(res.system_score, 90.0)
        self.assertEqual(len(res.projects), 1)

    def test_unhealthy_project_aggregation(self):
        """Test GET_OVERVIEW on an unhealthy project with failing tests and low health score."""
        aggregator = DashboardAggregator(self.config)
        params = DashboardInputParams(project_path=self.temp_dir)

        subsystem_data = {
            "health": {
                "health_score": 45.0,
                "overall_status": "UNHEALTHY",
                "critical_findings": ["Outdated vulnerable dependency CVE-2026-999"],
                "warnings": ["High memory usage"],
                "timestamp": time.time(),
            },
            "tests": {
                "status": "FAILED",
                "failed": 3,
                "passed": 12,
                "timestamp": time.time(),
            },
        }

        res = aggregator.aggregate(params, subsystem_data=subsystem_data)

        self.assertNotEqual(res.system_status, "HEALTHY")
        self.assertLess(res.system_score, 90.0)
        self.assertEqual(res.tests["failed"], 3)
        self.assertTrue(len(res.attention_queue) > 0)

    def test_multiple_projects_aggregation(self):
        """Test aggregation across multiple projects in a portfolio."""
        aggregator = DashboardAggregator(self.config)
        params = DashboardInputParams(scope="SYSTEM")

        subsystem_data = {
            "projects": [
                {"project_name": "ProjectA", "tech_stack": "Next.js", "status": "HEALTHY"},
                {"project_name": "ProjectB", "tech_stack": "Python", "status": "DEGRADED"},
                {"project_name": "ProjectC", "tech_stack": "Node.js", "status": "CRITICAL"},
            ]
        }

        res = aggregator.aggregate(params, subsystem_data=subsystem_data)

        self.assertEqual(len(res.projects), 3)
        self.assertEqual(res.projects[0]["project_name"], "ProjectA")

    def test_active_and_recovered_incidents(self):
        """Test incident view aggregation separating active vs resolved incidents."""
        aggregator = DashboardAggregator(self.config)
        params = DashboardInputParams()

        subsystem_data = {
            "incidents": [
                {
                    "incident_id": "inc-001",
                    "title": "Payment Gateway Timeout",
                    "severity": "SEV-1",
                    "status": "OPEN",
                    "environment": "production",
                    "created_at": time.time() - 600,
                },
                {
                    "incident_id": "inc-002",
                    "title": "CPU Spike in Worker Node",
                    "severity": "SEV-3",
                    "status": "RESOLVED",
                    "environment": "production",
                    "created_at": time.time() - 3600,
                    "resolved_at": time.time() - 1800,
                },
            ]
        }

        res = aggregator.aggregate(params, subsystem_data=subsystem_data)

        self.assertEqual(len(res.incidents), 2)
        active_inc = [i for i in res.incidents if i["status"] == "OPEN"]
        self.assertEqual(len(active_inc), 1)
        self.assertEqual(active_inc[0]["incident_id"], "inc-001")

    def test_failed_and_successful_deployments(self):
        """Test deployment view aggregation distinguishing READY vs FAILED deployments."""
        aggregator = DashboardAggregator(self.config)
        params = DashboardInputParams()

        subsystem_data = {
            "deployments": [
                {
                    "deployment_id": "dep-v1.4.0",
                    "project": "AURA-Core",
                    "environment": "production",
                    "version": "v1.4.0",
                    "status": "READY",
                    "created_at": time.time() - 1200,
                },
                {
                    "deployment_id": "dep-v1.4.1-rc1",
                    "project": "AURA-Core",
                    "environment": "staging",
                    "version": "v1.4.1-rc1",
                    "status": "FAILED",
                    "created_at": time.time() - 300,
                },
            ]
        }

        res = aggregator.aggregate(params, subsystem_data=subsystem_data)

        self.assertEqual(len(res.deployments), 2)
        failed_dep = [d for d in res.deployments if d["status"] == "FAILED"]
        self.assertEqual(len(failed_dep), 1)

    def test_stale_monitoring_data_classification(self):
        """Test stale monitoring data is explicitly flagged as STALE when age > threshold."""
        aggregator = DashboardAggregator(self.config)
        params = DashboardInputParams(freshness_threshold_seconds=300.0)

        subsystem_data = {
            "deployments": [
                {
                    "deployment_id": "dep-old",
                    "status": "READY",
                    "created_at": time.time() - 600,  # 10 mins ago (> 300s)
                }
            ]
        }

        res = aggregator.aggregate(params, subsystem_data=subsystem_data)

        self.assertEqual(res.deployments[0]["freshness"], "STALE")
        self.assertEqual(res.data_freshness["overall"], "STALE")

    def test_missing_health_and_deployment_data(self):
        """Test graceful handling of missing health check and deployment data."""
        aggregator = DashboardAggregator(self.config)
        params = DashboardInputParams()

        res = aggregator.aggregate(params, subsystem_data={})

        self.assertEqual(res.health["overall_status"], "HEALTHY")
        self.assertEqual(res.health["freshness"], "NOT_AVAILABLE")
        self.assertEqual(len(res.deployments), 0)

    def test_git_dirty_state_view(self):
        """Test git dirty working tree state adds LOW priority attention queue item."""
        aggregator = DashboardAggregator(self.config)
        params = DashboardInputParams()

        subsystem_data = {
            "git_status": {
                "current_branch": "feature/dashboard",
                "head_commit": "abc1234",
                "working_tree_state": "DIRTY",
                "uncommitted_changes_count": 5,
                "timestamp": time.time(),
            }
        }

        res = aggregator.aggregate(params, subsystem_data=subsystem_data)

        self.assertEqual(res.git_status["working_tree_state"], "DIRTY")
        git_items = [i for i in res.attention_queue if i["source"] == "analyze_git_changes"]
        self.assertTrue(len(git_items) > 0)
        self.assertEqual(git_items[0]["priority"], "LOW")

    def test_critical_production_incident_prioritization(self):
        """Test active SEV-1 incident gets CRITICAL priority and depresses system health score."""
        aggregator = DashboardAggregator(self.config)
        params = DashboardInputParams()

        subsystem_data = {
            "incidents": [
                {
                    "incident_id": "inc-sev1-outage",
                    "title": "Complete Database Outage",
                    "severity": "SEV-1",
                    "status": "OPEN",
                    "environment": "production",
                    "created_at": time.time() - 300,
                }
            ]
        }

        res = aggregator.aggregate(params, subsystem_data=subsystem_data)

        self.assertEqual(res.system_status, "CRITICAL")
        self.assertLess(res.system_score, 40.0)
        self.assertEqual(res.attention_queue[0]["priority"], "CRITICAL")
        self.assertEqual(res.attention_queue[0]["recommended_next_capability"], "incident_management")

    def test_end_to_end_system_status_mission(self):
        """
        Test complete end-to-end system status mission:
        - Project A: Healthy production
        - Project B: Failed deployment
        - Project C: Active SEV-2 incident
        Query: 'Show me the current system status.'
        Expected: Aggregates projects, production states, incidents, deployments, health, generates prioritized attention queue, reports freshness, returns completed result.
        """
        service = ObservabilityDashboardCapability(bus=self.bus, config=self.config).service

        params = DashboardInputParams.from_dict({
            "query": "Show me the current system status.",
            "scope": "SYSTEM",
        })

        subsystem_data = {
            "projects": [
                {"project_name": "ProjectA", "tech_stack": "Next.js", "status": "HEALTHY"},
                {"project_name": "ProjectB", "tech_stack": "Python", "status": "DEGRADED"},
                {"project_name": "ProjectC", "tech_stack": "Node.js", "status": "UNHEALTHY"},
            ],
            "deployments": [
                {
                    "deployment_id": "dep-projB-fail",
                    "project": "ProjectB",
                    "environment": "production",
                    "status": "FAILED",
                    "created_at": time.time() - 900,
                }
            ],
            "incidents": [
                {
                    "incident_id": "inc-projC-sev2",
                    "title": "API Gateway Latency Failure",
                    "severity": "SEV-2",
                    "status": "INVESTIGATING",
                    "project": "ProjectC",
                    "environment": "production",
                    "created_at": time.time() - 400,
                }
            ],
            "health": {
                "health_score": 85.0,
                "overall_status": "DEGRADED",
                "critical_findings": [],
                "warnings": ["Memory consumption > 80%"],
                "timestamp": time.time(),
            },
        }

        # Run dashboard aggregator with full multi-project subsystem state
        res = service.aggregator.aggregate(params, subsystem_data=subsystem_data)

        self.assertEqual(res.status, "completed")
        self.assertEqual(len(res.projects), 3)
        self.assertEqual(len(res.deployments), 1)
        self.assertEqual(len(res.incidents), 1)

        # Check Attention Queue priorities (SEV-2 incident gets CRITICAL/HIGH, Failed deployment gets HIGH)
        self.assertTrue(len(res.attention_queue) >= 2)
        top_item = res.attention_queue[0]
        self.assertIn(top_item["priority"], ("CRITICAL", "HIGH"))

        # Verify EventBus sequence when capability runs via service.execute
        asyncio.run(service.execute(params))

        published_events = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published_events)
        self.assertIn("dashboard_query_started", published_events)
        self.assertIn("dashboard_data_collected", published_events)
        self.assertIn("dashboard_aggregation_completed", published_events)
        self.assertIn("dashboard_ready", published_events)
        self.assertIn("capability_completed", published_events)


if __name__ == "__main__":
    unittest.main()

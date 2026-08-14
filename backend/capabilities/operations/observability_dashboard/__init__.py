"""
observability_dashboard Capability Package.
Provides unified read-only operational dashboard aggregation across projects, environments, deployments, releases, incidents, health checks, test runner results, git state, and active alerts.
"""

from capabilities.operations.observability_dashboard.alert_view import AlertViewAggregator
from capabilities.operations.observability_dashboard.capability import ObservabilityDashboardCapability
from capabilities.operations.observability_dashboard.configuration import ObservabilityDashboardConfig
from capabilities.operations.observability_dashboard.dashboard_aggregator import DashboardAggregator
from capabilities.operations.observability_dashboard.deployment_view import DeploymentViewAggregator
from capabilities.operations.observability_dashboard.events import ObservabilityDashboardEvent
from capabilities.operations.observability_dashboard.git_view import GitViewAggregator
from capabilities.operations.observability_dashboard.health_view import HealthViewAggregator
from capabilities.operations.observability_dashboard.incident_view import IncidentViewAggregator
from capabilities.operations.observability_dashboard.models import (
    AttentionPriority,
    CorrelationRelationship,
    DashboardInputParams,
    DashboardScope,
    DashboardStatus,
    DataFreshness,
    ObservabilityDashboardResult,
    SupportedOperation,
)
from capabilities.operations.observability_dashboard.project_registry import ProjectRegistry
from capabilities.operations.observability_dashboard.release_view import ReleaseViewAggregator
from capabilities.operations.observability_dashboard.service import ObservabilityDashboardService
from capabilities.operations.observability_dashboard.test_view import TestViewAggregator

__all__ = [
    "ObservabilityDashboardCapability",
    "ObservabilityDashboardService",
    "DashboardInputParams",
    "ObservabilityDashboardResult",
    "DashboardScope",
    "DashboardStatus",
    "DataFreshness",
    "SupportedOperation",
    "AttentionPriority",
    "CorrelationRelationship",
    "ObservabilityDashboardConfig",
    "ObservabilityDashboardEvent",
    "ProjectRegistry",
    "DashboardAggregator",
    "DeploymentViewAggregator",
    "ReleaseViewAggregator",
    "IncidentViewAggregator",
    "HealthViewAggregator",
    "TestViewAggregator",
    "GitViewAggregator",
    "AlertViewAggregator",
]

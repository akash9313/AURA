"""
observability_dashboard Capability Events.
Published to EventBus during dashboard queries, aggregation, data freshness checks, and completion lifecycle.
"""

from enum import Enum


class ObservabilityDashboardEvent(Enum):
    """Event definitions for observability_dashboard capability."""
    CAPABILITY_STARTED = "capability_started"
    DASHBOARD_QUERY_STARTED = "dashboard_query_started"
    DASHBOARD_DATA_COLLECTED = "dashboard_data_collected"
    DASHBOARD_DATA_STALE = "dashboard_data_stale"
    DASHBOARD_AGGREGATION_COMPLETED = "dashboard_aggregation_completed"
    DASHBOARD_READY = "dashboard_ready"
    CAPABILITY_COMPLETED = "capability_completed"
    CAPABILITY_FAILED = "capability_failed"

"""
ProductionMonitorCapability Master Capability Wrapper.
Exposes standard AURA Capability interface for production_monitor.
"""

from typing import Any, Dict, Optional

from capabilities.developer.production_monitor.configuration import ProductionMonitorConfig
from capabilities.developer.production_monitor.models import (
    ProductionMonitorInputParams,
    ProductionMonitorResult,
)
from capabilities.developer.production_monitor.provider import MonitoringProvider
from capabilities.developer.production_monitor.service import ProductionMonitorService


class ProductionMonitorCapability:
    """
    Capability handler wrapping ProductionMonitorService.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[ProductionMonitorConfig] = None,
        provider: Optional[MonitoringProvider] = None,
    ):
        self.service = ProductionMonitorService(bus=bus, config=config, provider=provider)

    async def execute(self, inputs: Dict[str, Any]) -> ProductionMonitorResult:
        """
        Executes production_monitor capability.

        Args:
            inputs: Parameter dictionary matching supported inputs:
                    project_path, deployment_id, deployment_url, health_endpoint,
                    environment, monitoring_mode, interval, duration, failure_threshold,
                    latency_threshold, expected_status_codes, expected_content, timeout,
                    headers, secret_redaction_patterns, in_maintenance_window.

        Returns:
            ProductionMonitorResult payload.
        """
        params = ProductionMonitorInputParams.from_dict(inputs)
        return await self.service.execute(params)

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Tuple


class DeploymentProvider(ABC):
    @property
    @abstractmethod
    def provider_name(self) -> str:
        pass

    @abstractmethod
    def validate_credentials(self) -> Tuple[bool, str]:
        pass

    @abstractmethod
    def inspect_project(self, root_path: str) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def create_deployment(
        self,
        root_path: str,
        environment: str = "preview",
        target_project: Optional[str] = None,
    ) -> Tuple[bool, Optional[str], Optional[str], str]:
        pass

    @abstractmethod
    async def get_deployment_status(self, deployment_id: str) -> str:
        pass

    @abstractmethod
    def get_deployment_url(self, deployment_id: str) -> Optional[str]:
        pass

    @abstractmethod
    async def cancel_deployment(self, deployment_id: str) -> bool:
        pass

    @abstractmethod
    async def verify_deployment(self, deployment_url: str) -> Tuple[bool, Dict[str, Any]]:
        pass

"""
Abstract Deployment Provider Interface for deploy_project capability.
Defines required standard contract for cloud deployment providers (Vercel, Netlify, Cloudflare, etc.).
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Tuple


class DeploymentProvider(ABC):
    """
    Abstract interface for cloud deployment providers.
    """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the provider identifier name (e.g. 'vercel', 'netlify')."""
        pass

    @abstractmethod
    def validate_credentials(self) -> Tuple[bool, str]:
        """
        Validate provider authentication status without exposing tokens.

        Returns:
            Tuple of (is_authenticated_bool, status_message).
        """
        pass

    @abstractmethod
    def inspect_project(self, root_path: str) -> Dict[str, Any]:
        """
        Inspect project structure and provider configurations.

        Returns:
            Dictionary of provider project metadata.
        """
        pass

    @abstractmethod
    async def create_deployment(
        self,
        root_path: str,
        environment: str = "preview",
        target_project: Optional[str] = None,
    ) -> Tuple[bool, Optional[str], Optional[str], str]:
        """
        Create deployment on provider platform.

        Returns:
            Tuple of (success_bool, deployment_id, deployment_url, message_text).
        """
        pass

    @abstractmethod
    async def get_deployment_status(self, deployment_id: str) -> str:
        """
        Query current deployment status (PREPARING, DEPLOYING, READY, FAILED).
        """
        pass

    @abstractmethod
    def get_deployment_url(self, deployment_id: str) -> Optional[str]:
        """
        Get live deployment URL for deployment ID.
        """
        pass

    @abstractmethod
    async def cancel_deployment(self, deployment_id: str) -> bool:
        """
        Cancel active deployment.
        """
        pass

    @abstractmethod
    async def verify_deployment(self, deployment_url: str) -> Tuple[bool, Dict[str, Any]]:
        """
        Verify deployment reachability and health status via HTTP GET.
        """
        pass

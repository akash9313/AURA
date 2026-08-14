import logging
from typing import Any, Dict, Optional, Tuple

from capabilities.developer.deploy_project.service import DeployProjectService

logger = logging.getLogger("AURA.Capabilities.ReleaseRecovery.DeploymentRecovery")


class DeploymentRecoveryHandler:
    def __init__(self, deploy_service: Optional[DeployProjectService] = None):
        self.deploy_service = deploy_service or DeployProjectService()

    async def rollback_deployment(self, repo_path: str, target_version: str, target_commit: str) -> Tuple[bool, Dict[str, Any], str]:
        dep_res = await self.deploy_service.execute_deploy_project({
            "project_path": repo_path,
            "target_environment": "production",
        })

        dep_dict = dep_res.to_dict()
        dep_dict["target_version"] = target_version
        dep_dict["rolled_back_commit"] = target_commit

        if dep_res.status == "completed":
            return True, dep_dict, f"Successfully rolled back deployment to version '{target_version}' ({target_commit[:7]})."
        else:
            return False, dep_dict, f"Deployment rollback failed: {dep_res.error}"

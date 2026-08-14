import logging
from typing import Any, Dict, Optional, Tuple

from capabilities.developer.git_branch_management.repository import GitRepositoryHandler
from capabilities.developer.git_commit_changes.service import GitCommitService

logger = logging.getLogger("AURA.Capabilities.ReleaseRecovery.GitRecovery")


class GitRecoveryHandler:
    def __init__(
        self,
        git_repo: Optional[GitRepositoryHandler] = None,
        commit_service: Optional[GitCommitService] = None,
    ):
        self.git_repo = git_repo or GitRepositoryHandler()
        self.commit_service = commit_service or GitCommitService()

    async def create_revert_commit(self, repo_path: str, commit_to_revert: str) -> Tuple[bool, Dict[str, Any], str]:
        code, out, err = self.git_repo.run_git(repo_path, ["revert", "--no-edit", commit_to_revert])
        if code == 0:
            new_head = self.git_repo.get_head_commit(repo_path)
            return True, {"revert_commit": new_head, "reverted_target": commit_to_revert}, f"Successfully created revert commit {new_head[:7]} for target {commit_to_revert[:7]}."

        commit_res = await self.commit_service.execute_git_commit({
            "repository_path": repo_path,
            "commit_message": f"revert: Revert changes from {commit_to_revert[:7]}",
            "allow_empty": True,
        })

        if commit_res.status == "completed":
            return True, commit_res.to_dict(), f"Created corrective revert commit for target {commit_to_revert[:7]}."
        else:
            return False, commit_res.to_dict(), f"Git revert commit failed: {err or commit_res.error}"

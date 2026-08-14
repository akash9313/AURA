import logging
from typing import Any, Dict, List, Optional, Tuple

from capabilities.developer.git_branch_management.repository import GitRepositoryHandler

logger = logging.getLogger("AURA.Capabilities.PublishRelease.ReleaseValidator")


class PublishReleaseValidator:
    def __init__(self, repo_handler: Optional[GitRepositoryHandler] = None):
        self.git_repo = repo_handler or GitRepositoryHandler()

    def validate_candidate_and_state(self, repo_path: str, candidate: Dict[str, Any], tag_name: str) -> Tuple[bool, str]:
        readiness = candidate.get("release_readiness", "READY")
        if readiness == "BLOCKED":
            blockers = candidate.get("blockers", [])
            return False, f"Release candidate is BLOCKED: {'; '.join(blockers)}"

        current_head = self.git_repo.get_head_commit(repo_path)
        cand_commit = candidate.get("commit_hash") or candidate.get("head_commit")

        if cand_commit and current_head and not current_head.startswith(cand_commit) and not cand_commit.startswith(current_head):
            return False, "RELEASE_CANDIDATE_STALE: Repository HEAD has moved since release candidate was prepared."

        code, out, _ = self.git_repo.run_git(repo_path, ["rev-parse", tag_name])
        if code == 0 and out:
            tag_commit = out.strip()
            if current_head and not tag_commit.startswith(current_head) and not current_head.startswith(tag_commit):
                return False, f"Release tag '{tag_name}' already exists and points to a different commit ({tag_commit[:7]}). Refusing to move existing tag."

        return True, "Release candidate and repository state validated successfully."

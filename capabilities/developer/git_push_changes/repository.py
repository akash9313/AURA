import logging
import os
import re
import subprocess
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger("AURA.Capabilities.GitPush.Repository")


class GitPushRepositoryProvider:
    def is_git_repository(self, root_path: str) -> bool:
        if not os.path.isdir(root_path):
            return False

        git_dir = os.path.join(root_path, ".git")
        if os.path.exists(git_dir):
            return True

        res = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=root_path,
            capture_output=True,
            text=True,
        )
        if res.returncode == 0 and res.stdout.strip():
            top = os.path.abspath(res.stdout.strip())
            return os.path.abspath(root_path).lower() == top.lower()
        return False

    def get_current_branch(self, root_path: str) -> str:
        res = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=root_path,
            capture_output=True,
            text=True,
        )
        b = res.stdout.strip() if res.returncode == 0 else ""
        return b or "main"

    def is_working_tree_clean(self, root_path: str) -> bool:
        res = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=root_path,
            capture_output=True,
            text=True,
        )
        return res.returncode == 0 and not bool(res.stdout.strip())

    def get_remotes_sanitized(self, root_path: str) -> Dict[str, str]:
        res = subprocess.run(
            ["git", "remote", "-v"],
            cwd=root_path,
            capture_output=True,
            text=True,
        )
        remotes: Dict[str, str] = {}
        if res.returncode == 0:
            for line in res.stdout.splitlines():
                parts = line.split()
                if len(parts) >= 2:
                    name, url = parts[0], parts[1]
                    sanitized_url = re.sub(r"https?://([^@]+)@", "https://***@", url)
                    remotes[name] = sanitized_url
        return remotes

    def get_local_head(self, root_path: str) -> Optional[str]:
        res = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root_path,
            capture_output=True,
            text=True,
        )
        return res.stdout.strip() if res.returncode == 0 else None

    def get_remote_head(self, root_path: str, remote: str, branch: str) -> Optional[str]:
        target = f"{remote}/{branch}"
        res = subprocess.run(
            ["git", "rev-parse", target],
            cwd=root_path,
            capture_output=True,
            text=True,
        )
        return res.stdout.strip() if res.returncode == 0 else None

    def get_ahead_behind_counts(self, root_path: str, remote: str, branch: str) -> Tuple[int, int]:
        target = f"{remote}/{branch}"
        res = subprocess.run(
            ["git", "rev-list", "--left-right", "--count", f"{branch}...{target}"],
            cwd=root_path,
            capture_output=True,
            text=True,
        )
        if res.returncode == 0 and res.stdout.strip():
            parts = res.stdout.strip().split()
            if len(parts) >= 2:
                try:
                    return int(parts[0]), int(parts[1])
                except ValueError:
                    pass

        res_log = subprocess.run(
            ["git", "log", f"{target}..{branch}", "--oneline"],
            cwd=root_path,
            capture_output=True,
            text=True,
        )
        if res_log.returncode == 0:
            count = len(res_log.stdout.strip().splitlines()) if res_log.stdout.strip() else 0
            return count, 0
        return 1, 0

    def execute_push(
        self,
        root_path: str,
        remote: str,
        branch: str,
        set_upstream: bool = False,
    ) -> Tuple[bool, str]:
        args = ["git", "push"]
        if set_upstream:
            args.append("-u")
        args.extend([remote, branch])

        res = subprocess.run(
            args,
            cwd=root_path,
            capture_output=True,
            text=True,
        )
        output = (res.stdout + "\n" + res.stderr).strip()
        return res.returncode == 0, output

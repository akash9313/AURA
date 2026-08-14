import logging
import subprocess
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("AURA.Capabilities.ReleaseNotes.GitHistory")


class GitHistoryFetcher:
    def run_git(self, repo_path: str, args: List[str]) -> Tuple[int, str, str]:
        try:
            res = subprocess.run(
                ["git"] + args,
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=20,
            )
            return res.returncode, res.stdout.strip(), res.stderr.strip()
        except Exception as e:
            return 1, "", str(e)

    def get_latest_tags(self, repo_path: str) -> List[str]:
        code, out, _ = self.run_git(repo_path, ["tag", "--sort=-v:refname"])
        if code == 0 and out:
            return [t.strip() for t in out.splitlines() if t.strip()]
        return []

    def resolve_range(
        self,
        repo_path: str,
        from_ref: Optional[str] = None,
        to_ref: Optional[str] = None,
        tag: Optional[str] = None,
        commit_range: Optional[str] = None,
    ) -> Tuple[str, str, str]:
        if commit_range:
            parts = commit_range.split("..")
            f_ref = parts[0] if len(parts) > 0 else ""
            t_ref = parts[1] if len(parts) > 1 else "HEAD"
            return f_ref, t_ref, commit_range

        tags = self.get_latest_tags(repo_path)

        if from_ref and to_ref:
            return from_ref, to_ref, f"{from_ref}..{to_ref}"

        if tag:
            return tag, "HEAD", f"{tag}..HEAD"

        if len(tags) >= 2:
            return tags[1], tags[0], f"{tags[1]}..{tags[0]}"
        elif len(tags) == 1:
            return tags[0], "HEAD", f"{tags[0]}..HEAD"

        code, out, _ = self.run_git(repo_path, ["rev-list", "--count", "HEAD"])
        cnt = int(out) if (code == 0 and out.isdigit()) else 1
        if cnt > 10:
            return "HEAD~10", "HEAD", "HEAD~10..HEAD"

        return "", "HEAD", "HEAD"

    def fetch_commits(self, repo_path: str, range_str: str) -> List[Dict[str, str]]:
        cmd = ["log", "--format=%H|%an|%s"]
        if range_str and range_str != "HEAD":
            cmd.append(range_str)

        code, out, _ = self.run_git(repo_path, cmd)
        commits: List[Dict[str, str]] = []
        if code == 0 and out:
            for line in out.splitlines():
                parts = line.split("|", 2)
                if len(parts) >= 3:
                    commits.append({
                        "hash": parts[0],
                        "author": parts[1],
                        "message": parts[2],
                    })
        return commits

    def fetch_changed_files(self, repo_path: str, range_str: str) -> List[str]:
        cmd = ["diff", "--name-only"]
        if range_str and range_str != "HEAD":
            cmd.append(range_str)

        code, out, _ = self.run_git(repo_path, cmd)
        if code == 0 and out:
            return [f.strip() for f in out.splitlines() if f.strip()]
        return []

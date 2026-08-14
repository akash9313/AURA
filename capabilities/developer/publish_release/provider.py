from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple


class ReleaseProvider(ABC):
    @abstractmethod
    def validate_auth(self, repo_path: str) -> Tuple[bool, str]:
        pass

    @abstractmethod
    def publish_release(
        self,
        repo_path: str,
        tag_name: str,
        title: str,
        notes: str,
        artifacts: List[str],
        draft: bool = False,
        prerelease: bool = False,
    ) -> Tuple[bool, Optional[str], Optional[str], str]:
        pass

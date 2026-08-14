import logging
import os
import re
from typing import Optional, Tuple

from capabilities.developer.generate_project_readme.configuration import GenerateReadmeConfig

logger = logging.getLogger("AURA.Capabilities.GenerateReadme.FileWriter")


class PathTraversalError(Exception):
    pass


class SecretInDocumentationError(Exception):
    pass


class FileWriter:
    def __init__(self, config: Optional[GenerateReadmeConfig] = None):
        self.config = config or GenerateReadmeConfig()

    def write_readme(
        self,
        root_path: str,
        content: str,
        output_filename: str = "README.md",
        mode: str = "create",
        overwrite: bool = False,
    ) -> Tuple[bool, str, str]:
        root_path = os.path.abspath(root_path)

        target_path = os.path.abspath(os.path.join(root_path, output_filename))
        if not target_path.startswith(root_path):
            raise PathTraversalError(f"Security boundary violation: target path '{output_filename}' is outside project root!")

        if self.config.secret_scan_enabled:
            self._scan_for_secrets(content)

        if mode == "preview":
            return True, target_path, "Preview ready. File not modified."

        if mode == "create" and os.path.exists(target_path) and not overwrite:
            return False, target_path, f"File '{output_filename}' already exists. Use mode='update', mode='regenerate', or overwrite=True."

        try:
            with open(target_path, "w", encoding="utf-8") as f:
                f.write(content)
            return True, target_path, f"Successfully wrote {output_filename}"
        except Exception as e:
            return False, target_path, str(e)

    def _scan_for_secrets(self, content: str) -> None:
        secret_patterns = [
            r"ghp_[a-zA-Z0-9]{36}",
            r"sk_live_[a-zA-Z0-9]{24}",
            r"-----BEGIN (RSA|OPENSSH|EC|PRIVATE) KEY-----",
            r"(?i)password\s*=\s*['\"][^'\"]{8,}['\"]",
        ]
        for pat in secret_patterns:
            if re.search(pat, content):
                raise SecretInDocumentationError(f"Secret pattern matched in generated README content! (Pattern: {pat})")

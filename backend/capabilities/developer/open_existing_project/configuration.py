"""
open_existing_project Capability Configuration.
Configures search root directories, preferred editor mappings, timeouts, and max search depths.
"""

import os
from dataclasses import dataclass, field
from typing import List


def default_search_roots() -> List[str]:
    home = os.path.expanduser("~")
    candidates = [
        os.path.abspath("."),
        os.path.join(home, "Documents"),
        os.path.join(home, "Projects"),
        os.path.join(home, "workspace"),
        os.path.join(home, "Development"),
    ]
    return [p for p in candidates if os.path.exists(p)]


@dataclass
class OpenProjectConfig:
    """Configuration parameters for open_existing_project capability."""
    search_roots: List[str] = field(default_factory=default_search_roots)
    preferred_editors: List[str] = field(default_factory=lambda: ["code", "cursor", "devenv", "idea", "pycharm", "studio"])
    max_search_depth: int = 4
    editor_startup_timeout_sec: float = 15.0
    auto_focus_window: bool = True
    max_candidates_limit: int = 5

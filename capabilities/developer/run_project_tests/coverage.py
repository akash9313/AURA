import json
import logging
import os
from typing import Any, Dict, Optional

logger = logging.getLogger("AURA.Capabilities.RunTests.Coverage")


class CoverageCollector:
    def collect_coverage(self, root_path: str) -> Optional[Dict[str, Any]]:
        root_path = os.path.abspath(root_path)

        json_cov = os.path.join(root_path, "coverage", "coverage-final.json")
        if os.path.exists(json_cov):
            try:
                with open(json_cov, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return {"files_covered": len(data), "format": "istanbul"}
            except Exception:
                pass

        if os.path.exists(os.path.join(root_path, ".coverage")):
            return {"format": "coverage.py", "available": True}

        return None

import logging
import os
from typing import Dict, List, Set

logger = logging.getLogger("AURA.Capabilities.GitAnalysis.FileClassifier")


class FileClassifier:
    def classify_files(self, files: List[str]) -> Dict[str, List[str]]:
        categories: Dict[str, List[str]] = {
            "source_code": [],
            "test": [],
            "configuration": [],
            "documentation": [],
            "dependency": [],
            "lockfile": [],
            "asset": [],
            "ci_cd": [],
            "infrastructure": [],
            "database_migration": [],
            "environment": [],
            "unknown": [],
        }

        for f in files:
            f_lower = f.lower()
            base = os.path.basename(f_lower)
            ext = os.path.splitext(f_lower)[1]

            if "migration" in f_lower or "alembic" in f_lower or base.endswith(".sql"):
                categories["database_migration"].append(f)
            elif base.startswith(".env") or "env.example" in base:
                categories["environment"].append(f)
            elif base in ("package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "pipfile.lock", "pubspec.lock", "bun.lockb"):
                categories["lockfile"].append(f)
            elif base in ("package.json", "requirements.txt", "pyproject.toml", "pubspec.yaml", "pom.xml", "build.gradle"):
                categories["dependency"].append(f)
            elif ".github/" in f_lower or "gitlab-ci" in f_lower or base == "jenkinsfile":
                categories["ci_cd"].append(f)
            elif "dockerfile" in base or "docker-compose" in base or "terraform" in f_lower:
                categories["infrastructure"].append(f)
            elif "test" in f_lower or "spec" in f_lower or base.startswith("test_") or base.endswith("_test.py"):
                categories["test"].append(f)
            elif ext in (".md", ".rst", ".txt") or "docs/" in f_lower or base in ("readme", "license"):
                categories["documentation"].append(f)
            elif ext in (".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".dart", ".cpp", ".c", ".go", ".rs", ".html"):
                categories["source_code"].append(f)
            elif ext in (".json", ".yaml", ".yml", ".toml", ".ini", ".conf"):
                categories["configuration"].append(f)
            elif ext in (".png", ".jpg", ".jpeg", ".svg", ".ico", ".css", ".scss"):
                categories["asset"].append(f)
            else:
                categories["unknown"].append(f)

        return {k: v for k, v in categories.items() if len(v) > 0}

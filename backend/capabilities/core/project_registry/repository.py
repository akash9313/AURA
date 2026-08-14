"""
project_registry Repository Subsystem.
Thread-safe disk storage and persistence manager for registered AURA project models and default selection.
"""

import json
import os
import threading
import time
from typing import Any, Dict, List, Optional

from core.project_registry.configuration import ProjectRegistryConfig
from core.project_registry.models import ProjectModel


class ProjectRepository:
    """Thread-safe persistent repository for AURA project registry records."""

    def __init__(self, config: Optional[ProjectRegistryConfig] = None):
        self.config = config or ProjectRegistryConfig()
        self._lock = threading.RLock()
        self._cache: Dict[str, ProjectModel] = {}
        self._default_project_id: Optional[str] = None
        self.storage_path: Optional[str] = None

    def _resolve_storage_path(self, workspace_path: Optional[str] = None) -> str:
        """Determines persistence file path."""
        if workspace_path and os.path.exists(workspace_path):
            aura_dir = os.path.join(workspace_path, ".aura")
            os.makedirs(aura_dir, exist_ok=True)
            return os.path.join(aura_dir, self.config.storage_file_name)

        # Fallback to user app data directory
        app_dir = os.path.join(os.path.expanduser("~"), ".aura", "registry")
        os.makedirs(app_dir, exist_ok=True)
        return os.path.join(app_dir, self.config.storage_file_name)

    def load_from_disk(self, workspace_path: Optional[str] = None) -> None:
        """
        Loads project records from disk persistence file into memory cache.
        """
        with self._lock:
            self.storage_path = self._resolve_storage_path(workspace_path)
            if not os.path.exists(self.storage_path):
                return

            try:
                with open(self.storage_path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                self._cache.clear()
                self._default_project_id = data.get("default_project_id")

                projects_raw = data.get("projects") or []
                for p_dict in projects_raw:
                    p = ProjectModel.from_dict(p_dict)
                    self._cache[p.project_id] = p

            except Exception:
                pass

    def save_to_disk(self, workspace_path: Optional[str] = None) -> None:
        """
        Persists current memory cache to disk JSON file.
        """
        with self._lock:
            path = self.storage_path or self._resolve_storage_path(workspace_path)
            os.makedirs(os.path.dirname(path), exist_ok=True)

            data = {
                "default_project_id": self._default_project_id,
                "saved_at": time.time(),
                "projects": [p.to_dict() for p in self._cache.values()],
            }

            try:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
            except Exception:
                pass

    def get_all(self) -> List[ProjectModel]:
        """Returns all cached projects."""
        with self._lock:
            return list(self._cache.values())

    def get(self, project_id: str) -> Optional[ProjectModel]:
        """Retrieves a project by ID."""
        with self._lock:
            return self._cache.get(project_id)

    def find_by_canonical_path(self, canonical_path: str) -> Optional[ProjectModel]:
        """Finds project by matching canonical filesystem path."""
        with self._lock:
            norm_target = os.path.normcase(os.path.normpath(canonical_path))
            for p in self._cache.values():
                norm_p = os.path.normcase(os.path.normpath(p.local_path))
                if norm_p == norm_target:
                    return p
            return None

    def find_by_repository_path(self, repo_path: str) -> Optional[ProjectModel]:
        """Finds project by matching repository path."""
        with self._lock:
            norm_target = os.path.normcase(os.path.normpath(repo_path))
            for p in self._cache.values():
                if p.repository_path:
                    norm_repo = os.path.normcase(os.path.normpath(p.repository_path))
                    if norm_repo == norm_target:
                        return p
            return None

    def save(self, project: ProjectModel) -> None:
        """Saves or updates a project model in repository."""
        with self._lock:
            project.updated_at = time.time()
            self._cache[project.project_id] = project
            if project.is_default:
                self._default_project_id = project.project_id
                for p_id, p in self._cache.items():
                    if p_id != project.project_id:
                        p.is_default = False

    def delete(self, project_id: str) -> bool:
        """Removes a project record from repository."""
        with self._lock:
            if project_id in self._cache:
                del self._cache[project_id]
                if self._default_project_id == project_id:
                    self._default_project_id = None
                return True
            return False

    def set_default(self, project_id: str) -> bool:
        """Sets target project as system default."""
        with self._lock:
            if project_id not in self._cache:
                return False

            self._default_project_id = project_id
            for p_id, p in self._cache.items():
                p.is_default = (p_id == project_id)
            return True

    def get_default(self) -> Optional[ProjectModel]:
        """Returns current default project model."""
        with self._lock:
            if self._default_project_id and self._default_project_id in self._cache:
                return self._cache[self._default_project_id]
            for p in self._cache.values():
                if p.is_default:
                    return p
            return None

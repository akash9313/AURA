import logging
import os
import time
from typing import Any, List, Optional, Tuple

from capabilities.developer.open_existing_project.configuration import OpenProjectConfig
from capabilities.developer.open_existing_project.models import (
    OpenProjectInputParams,
    ProjectCandidate,
    ProjectMetadata,
)
from capabilities.developer.open_existing_project.project_detector import ProjectDetector

logger = logging.getLogger("AURA.Capabilities.OpenProject.ProjectLocator")


class ProjectNotFoundError(Exception):
    pass


class ProjectLocator:
    def __init__(self, config: Optional[OpenProjectConfig] = None, memory_service: Any = None):
        self.config = config or OpenProjectConfig()
        self.memory_service = memory_service
        self.detector = ProjectDetector()

    def locate_project(self, params: OpenProjectInputParams) -> Tuple[Optional[ProjectMetadata], List[ProjectCandidate]]:
        if params.absolute_path:
            abs_p = os.path.abspath(params.absolute_path)
            if os.path.exists(abs_p) and os.path.isdir(abs_p):
                return self.detector.detect_project(abs_p), []

        if params.relative_path:
            rel_p = os.path.abspath(params.relative_path)
            if os.path.exists(rel_p) and os.path.isdir(rel_p):
                return self.detector.detect_project(rel_p), []

        if params.workspace_path:
            ws_p = os.path.abspath(params.workspace_path)
            if os.path.exists(ws_p) and os.path.isdir(ws_p):
                return self.detector.detect_project(ws_p), []

        query_name = (params.project_name or "").strip()

        if query_name and self.memory_service:
            try:
                mem_matches = self.memory_service.search_similar_missions_for_planner(query_name, top_k=3)
                for match in mem_matches:
                    r_path = match.mission_record.verification_evidence.get("project_path") or match.mission_record.goal
                    if r_path and os.path.exists(r_path) and os.path.isdir(r_path):
                        return self.detector.detect_project(r_path), []
            except Exception:
                pass

        if query_name:
            candidates = self._search_roots_for_project(query_name)
            if len(candidates) == 1:
                return self.detector.detect_project(candidates[0].path), []
            elif len(candidates) > 1:
                return None, candidates

        raise ProjectNotFoundError(f"Could not locate project matching query '{query_name or params.absolute_path or params.relative_path}'")

    def _search_roots_for_project(self, query_name: str) -> List[ProjectCandidate]:
        query_lower = query_name.lower()
        candidates: List[ProjectCandidate] = []
        visited = set()

        for root in self.config.search_roots:
            if not os.path.exists(root) or not os.path.isdir(root):
                continue

            for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
                rel = os.path.relpath(dirpath, root)
                depth = 0 if rel == "." else rel.count(os.sep) + 1
                if depth > self.config.max_search_depth:
                    dirnames.clear()
                    continue

                dirnames[:] = [d for d in dirnames if d not in ("node_modules", ".git", "venv", ".venv", "__pycache__", "dist", "build")]

                folder_basename = os.path.basename(dirpath)
                if folder_basename.lower() == query_lower or query_lower in folder_basename.lower():
                    if dirpath not in visited:
                        visited.add(dirpath)
                        meta = self.detector.detect_project(dirpath)
                        candidates.append(ProjectCandidate(
                            project_name=meta.project_name,
                            path=meta.root_path,
                            project_type=meta.project_type,
                            last_modified=meta.last_modified,
                            git_repository=meta.git_repository,
                        ))

                        if len(candidates) >= self.config.max_candidates_limit:
                            break

            if len(candidates) >= self.config.max_candidates_limit:
                break

        return candidates

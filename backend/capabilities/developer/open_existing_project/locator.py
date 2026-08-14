"""
Project Locator for open_existing_project capability.
Implements 6-tier project resolution priority and safe bounded filesystem search.
"""

import logging
import os
import time
from typing import List, Optional, Tuple

from capabilities.developer.open_existing_project.configuration import OpenProjectConfig
from capabilities.developer.open_existing_project.models import (
    OpenProjectInputParams,
    ProjectCandidate,
    ProjectMetadata,
)
from capabilities.developer.open_existing_project.project_detector import ProjectDetector

logger = logging.getLogger("AURA.Capabilities.OpenProject.ProjectLocator")


class ProjectNotFoundError(Exception):
    """Raised when no matching project directory is found."""
    pass


class ProjectLocator:
    """
    Locates target project using structured 6-tier resolution priority.
    """

    def __init__(self, config: Optional[OpenProjectConfig] = None, memory_service: Any = None):
        self.config = config or OpenProjectConfig()
        self.memory_service = memory_service
        self.detector = ProjectDetector()

    def locate_project(self, params: OpenProjectInputParams) -> Tuple[Optional[ProjectMetadata], List[ProjectCandidate]]:
        """
        Locate project directory following resolution priority:
        1. Explicit absolute path
        2. Explicit relative path
        3. Mission Memory lookup
        4. Configured workspace directories
        5. Git repositories search
        6. Project-name search in search roots

        Returns:
            Tuple of (Optional[ProjectMetadata], List[ProjectCandidate]).
        """
        logger.info(f"Locating project for params: {params}...")

        # Tier 1: Explicit absolute path
        if params.absolute_path:
            abs_p = os.path.abspath(params.absolute_path)
            if os.path.exists(abs_p) and os.path.isdir(abs_p):
                meta = self.detector.detect_project(abs_p)
                logger.info(f"Tier 1 Match: Absolute path '{abs_p}'")
                return meta, []
            else:
                logger.warning(f"Tier 1 Failed: Absolute path '{abs_p}' does not exist or is not a directory.")

        # Tier 2: Explicit relative path
        if params.relative_path:
            rel_p = os.path.abspath(params.relative_path)
            if os.path.exists(rel_p) and os.path.isdir(rel_p):
                meta = self.detector.detect_project(rel_p)
                logger.info(f"Tier 2 Match: Relative path '{rel_p}'")
                return meta, []

        # Workspace path fallback check
        if params.workspace_path:
            ws_p = os.path.abspath(params.workspace_path)
            if os.path.exists(ws_p) and os.path.isdir(ws_p):
                meta = self.detector.detect_project(ws_p)
                logger.info(f"Explicit Workspace Match: '{ws_p}'")
                return meta, []

        query_name = (params.project_name or "").strip()

        # Tier 3: Mission Memory lookup
        if query_name and self.memory_service:
            try:
                mem_matches = self.memory_service.search_similar_missions_for_planner(query_name, top_k=3)
                for match in mem_matches:
                    r_path = match.mission_record.verification_evidence.get("project_path") or match.mission_record.goal
                    if r_path and os.path.exists(r_path) and os.path.isdir(r_path):
                        meta = self.detector.detect_project(r_path)
                        logger.info(f"Tier 3 Match (Mission Memory): '{r_path}'")
                        return meta, []
            except Exception as e:
                logger.warning(f"Tier 3 Mission Memory lookup warning: {e}")

        # Tiers 4, 5, 6: Search in configured search roots
        if query_name:
            candidates = self._search_roots_for_project(query_name)
            if len(candidates) == 1:
                meta = self.detector.detect_project(candidates[0].path)
                logger.info(f"Single Candidate Match: '{candidates[0].path}'")
                return meta, []
            elif len(candidates) > 1:
                logger.info(f"Ambiguous Match: Found {len(candidates)} matching projects for query '{query_name}'")
                return None, candidates

        raise ProjectNotFoundError(f"Could not locate project matching query '{query_name or params.absolute_path or params.relative_path}'")

    def _search_roots_for_project(self, query_name: str) -> List[ProjectCandidate]:
        """Bounded search across configured search roots."""
        query_lower = query_name.lower()
        candidates: List[ProjectCandidate] = []
        visited = set()

        for root in self.config.search_roots:
            if not os.path.exists(root) or not os.path.isdir(root):
                continue

            for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
                # Enforce max depth constraint
                rel = os.path.relpath(dirpath, root)
                depth = 0 if rel == "." else rel.count(os.sep) + 1
                if depth > self.config.max_search_depth:
                    dirnames.clear()
                    continue

                # Skip node_modules, .git, venv subdirectories from descending further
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

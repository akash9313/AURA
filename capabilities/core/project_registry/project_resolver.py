"""
project_registry Project Resolver Subsystem.
Resolves projects by ID, exact name, local path, repo path, Git remote, CWD, default project, or search query.
Calculates resolution confidence scores and flags ambiguous candidate matches.
"""

import os
from typing import Any, Dict, List, Optional, Tuple

from core.project_registry.models import ProjectModel


class ProjectResolver:
    """Resolves project identity across workspace and registry inputs."""

    @classmethod
    def resolve(
        cls,
        projects: List[ProjectModel],
        default_project_id: Optional[str] = None,
        project_id: Optional[str] = None,
        project_name: Optional[str] = None,
        project_path: Optional[str] = None,
        query: Optional[str] = None,
        cwd: Optional[str] = None,
    ) -> Tuple[Optional[ProjectModel], float, bool, List[Dict[str, Any]]]:
        """
        Resolves project matching query or parameters.

        Returns:
            Tuple of (resolved_project, confidence_score, is_ambiguous, candidates_list).
        """
        if not projects:
            return None, 0.0, False, []

        candidates: List[Tuple[ProjectModel, float, str]] = []

        # 1. Match by Project ID (Confidence: 1.0)
        if project_id:
            for p in projects:
                if p.project_id.lower() == project_id.strip().lower():
                    return p, 1.0, False, [cls._candidate_dict(p, 1.0, "Exact Project ID match")]

        # 2. Match by Canonical Local Path (Confidence: 1.0)
        target_path = project_path or (query if query and os.path.exists(query) else None)
        if target_path:
            norm_target = os.path.normcase(os.path.realpath(os.path.abspath(target_path)))
            for p in projects:
                norm_p = os.path.normcase(os.path.realpath(os.path.abspath(p.local_path)))
                if norm_p == norm_target:
                    return p, 1.0, False, [cls._candidate_dict(p, 1.0, "Exact canonical path match")]

        # 3. Match by Repository Path (Confidence: 0.9)
        if target_path:
            norm_target = os.path.normcase(os.path.realpath(os.path.abspath(target_path)))
            for p in projects:
                if p.repository_path:
                    norm_repo = os.path.normcase(os.path.realpath(os.path.abspath(p.repository_path)))
                    if norm_repo == norm_target:
                        candidates.append((p, 0.9, "Exact repository path match"))

        # 4. Match by Exact Name or Display Name (Confidence: 0.85)
        search_name = project_name or query
        if search_name:
            s_clean = search_name.strip().lower()
            for p in projects:
                if p.name.lower() == s_clean or p.display_name.lower() == s_clean:
                    candidates.append((p, 0.85, f"Exact name match: '{p.name}'"))

        # 5. Match by Git Remote Metadata (Confidence: 0.80)
        if query:
            q_clean = query.strip().lower()
            for p in projects:
                for rem_name, rem_url in p.git_remote_metadata.items():
                    if q_clean in rem_url.lower():
                        candidates.append((p, 0.80, f"Git remote match: '{rem_url}'"))

        # 6. Match by CWD Subpath (Confidence: 0.75)
        if cwd and os.path.exists(cwd):
            norm_cwd = os.path.normcase(os.path.realpath(os.path.abspath(cwd)))
            for p in projects:
                norm_p = os.path.normcase(os.path.realpath(os.path.abspath(p.local_path)))
                if norm_cwd.startswith(norm_p + os.sep) or norm_cwd == norm_p:
                    candidates.append((p, 0.75, "CWD path enclosure match"))

        # 7. Match by Default Project (Confidence: 0.70)
        if default_project_id and not candidates:
            for p in projects:
                if p.project_id == default_project_id or p.is_default:
                    candidates.append((p, 0.70, "System default project match"))

        # 8. Substring / Fuzzy Search Match (Confidence: 0.50)
        if search_name and not candidates:
            s_clean = search_name.strip().lower()
            for p in projects:
                if s_clean in p.name.lower() or s_clean in p.display_name.lower() or s_clean in p.local_path.lower():
                    candidates.append((p, 0.50, f"Fuzzy name substring match: '{p.name}'"))

        if not candidates:
            return None, 0.0, False, []

        # Sort candidates by confidence descending
        candidates.sort(key=lambda x: x[1], reverse=True)

        highest_conf = candidates[0][1]
        top_matches = [c for c in candidates if c[1] == highest_conf]

        # Candidate dict list for output
        cand_list = [cls._candidate_dict(c[0], c[1], c[2]) for c in candidates]

        # Ambiguity check: If multiple candidates share top confidence < 1.0
        if len(top_matches) > 1 and highest_conf < 1.0:
            return None, highest_conf, True, cand_list

        return candidates[0][0], highest_conf, False, cand_list

    @staticmethod
    def _candidate_dict(project: ProjectModel, confidence: float, reason: str) -> Dict[str, Any]:
        return {
            "project_id": project.project_id,
            "project_name": project.name,
            "project_path": project.local_path,
            "repository_path": project.repository_path,
            "confidence": round(confidence, 2),
            "reason": reason,
        }

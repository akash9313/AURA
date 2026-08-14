"""
Snapshot Verifier for project_snapshot_restore capability.
Recalculates file hashes post-restoration and compares against snapshot manifest.
"""

import logging
import os
from typing import Any, Dict, Optional, Tuple

from capabilities.developer.project_snapshot_restore.models import SnapshotManifest
from capabilities.developer.project_snapshot_restore.project_state import ProjectStateInspector
from verification.models import GoalVerificationResult
from verification.service import GoalVerificationService

logger = logging.getLogger("AURA.Capabilities.Snapshot.Verifier")


class SnapshotVerifier:
    """
    Verifies project snapshot restoration integrity.
    """

    def __init__(self, goal_verifier: Optional[GoalVerificationService] = None):
        self.goal_verifier = goal_verifier or GoalVerificationService()
        self.state_inspector = ProjectStateInspector()

    async def verify_restoration(
        self,
        root_path: str,
        snapshot_manifest: SnapshotManifest,
        restored_files: list,
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Verify post-restore project state.

        Returns:
            Tuple of (is_verified_bool, verification_status_str, evidence_dict).
        """
        root_path = os.path.abspath(root_path)
        curr_manifest, _ = self.state_inspector.inspect_state(root_path)

        mismatches = []
        for rel_p, expected_hash in snapshot_manifest.file_manifest.items():
            curr_hash = curr_manifest.get(rel_p)
            if curr_hash != expected_hash:
                mismatches.append(rel_p)

        if not mismatches:
            v_status = "RESTORED"
            is_verified = True
        elif len(mismatches) < len(snapshot_manifest.file_manifest):
            v_status = "PARTIALLY_RESTORED"
            is_verified = False
        else:
            v_status = "FAILED"
            is_verified = False

        evidence: Dict[str, Any] = {
            "root_path": root_path,
            "snapshot_id": snapshot_manifest.snapshot_id,
            "expected_file_count": len(snapshot_manifest.file_manifest),
            "restored_file_count": len(restored_files),
            "mismatch_count": len(mismatches),
            "verification_status": v_status,
        }

        v_res: GoalVerificationResult = await self.goal_verifier.verify_goal(
            goal_id=f"snapshot_restore_{snapshot_manifest.snapshot_id}",
            goal_description=f"Verify restoration of snapshot {snapshot_manifest.snapshot_id}",
            expected_outcome={"hashes_match": True},
        )

        evidence["summary"] = v_res.reason
        logger.info(f"Snapshot Restoration verification finished: status='{v_status}' (mismatches={len(mismatches)})")
        return is_verified, v_status, evidence

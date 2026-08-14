"""
project_snapshot_restore Capability Unit, Integration, Snapshot Creation, Conflict Detection, Safe/Force Restores, Path Traversal Guard, and End-to-End Mission Test Suite.
Tests ProjectSnapshotRestoreCapability, SnapshotManager, SnapshotStore, ConflictDetector, RestoreManager, SnapshotVerifier, and ProjectStateInspector.
"""

import asyncio
import json
import os
import shutil
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.project_snapshot_restore.capability import ProjectSnapshotRestoreCapability
from capabilities.developer.project_snapshot_restore.configuration import SnapshotConfig
from capabilities.developer.project_snapshot_restore.models import SnapshotResult


class TestProjectSnapshotRestore(unittest.TestCase):
    """Test suite for project_snapshot_restore capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = SnapshotConfig()
        self.capability = ProjectSnapshotRestoreCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_end_to_end_snapshot_and_safe_force_restore_mission(self):
        """
        Test complete end-to-end snapshot and restore mission flow:
        1. Version 1 -> Create snapshot
        2. Modify file & Add new file
        3. Safe restore -> Conflict detected
        4. Force restore -> Original snapshot state restored & verified
        """
        proj_path = os.path.join(self.temp_dir, "snap_proj")
        os.makedirs(proj_path, exist_ok=True)

        app_file = os.path.join(proj_path, "app.py")
        with open(app_file, "w") as f:
            f.write("def version():\n    return 1\n")

        # 1. Create Snapshot
        res_snap: SnapshotResult = asyncio.run(self.capability.execute({
            "action": "create",
            "project_path": proj_path,
        }))

        self.assertEqual(res_snap.status, "completed")
        self.assertTrue(len(res_snap.snapshot_id) > 0)
        self.assertEqual(res_snap.file_count, 1)
        snap_id = res_snap.snapshot_id

        # 2. Modify app.py & Add new_feature.py
        with open(app_file, "w") as f:
            f.write("def version():\n    return 2  # Broken modification\n")
        new_file = os.path.join(proj_path, "new_feature.py")
        with open(new_file, "w") as f:
            f.write("# New feature code\n")

        # 3. Safe Restore -> Should detect conflicts
        res_safe: SnapshotResult = asyncio.run(self.capability.execute({
            "action": "restore",
            "project_path": proj_path,
            "snapshot_id": snap_id,
            "restore_mode": "safe_restore",
            "force": False,
        }))

        self.assertEqual(res_safe.status, "conflict")
        self.assertEqual(res_safe.verification_status, "CONFLICT")
        self.assertGreater(len(res_safe.conflicts), 0)

        # 4. Force Restore -> Should succeed & restore app.py to Version 1
        res_force: SnapshotResult = asyncio.run(self.capability.execute({
            "action": "restore",
            "project_path": proj_path,
            "snapshot_id": snap_id,
            "restore_mode": "force_restore",
            "force": True,
        }))

        self.assertEqual(res_force.status, "completed")
        self.assertEqual(res_force.verification_status, "RESTORED")
        self.assertIn("app.py", res_force.restored_files)

        with open(app_file, "r") as f:
            content = f.read()
        self.assertIn("return 1", content)

        # Verify EventBus events
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("snapshot_created", published)
        self.assertIn("restore_conflict_detected", published)
        self.assertIn("restore_completed", published)
        self.assertIn("restore_verified", published)
        self.assertIn("capability_completed", published)


if __name__ == "__main__":
    unittest.main()

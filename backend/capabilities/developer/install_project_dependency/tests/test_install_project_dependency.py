"""
install_project_dependency Capability Unit, Integration, Package Manager Detection, Command Building, Security, and End-to-End Test Suite.
Tests InstallProjectDependencyCapability, PackageManagerDetector, CommandBuilder, DependencyResolver, and DependencyVerifier.
"""

import asyncio
import os
import shutil
import tempfile
import unittest
from unittest.mock import MagicMock

from capabilities.developer.install_project_dependency.capability import InstallProjectDependencyCapability
from capabilities.developer.install_project_dependency.command_builder import CommandBuilder, UnsafePackageNameError
from capabilities.developer.install_project_dependency.configuration import InstallDependencyConfig
from capabilities.developer.install_project_dependency.dependency_resolver import DependencyResolver
from capabilities.developer.install_project_dependency.models import DependencyInstallState, InstallDependencyResult
from capabilities.developer.install_project_dependency.package_manager import PackageManagerDetector
from capabilities.developer.install_project_dependency.verifier import DependencyVerifier


class TestInstallProjectDependency(unittest.TestCase):
    """Test suite for install_project_dependency capability."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.bus = MagicMock()
        self.config = InstallDependencyConfig(install_timeout_sec=5.0)
        self.capability = InstallProjectDependencyCapability(bus=self.bus, config=self.config)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _create_mock_project(self, folder_name: str, files: dict) -> str:
        p_path = os.path.join(self.temp_dir, folder_name)
        os.makedirs(p_path, exist_ok=True)
        for fname, content in files.items():
            f_full = os.path.join(p_path, fname)
            os.makedirs(os.path.dirname(f_full), exist_ok=True)
            with open(f_full, "w") as f:
                f.write(content)
        return p_path

    def test_package_manager_detection(self):
        """Test PackageManagerDetector lockfile priority detection."""
        pm = PackageManagerDetector()

        # pnpm
        pnpm_dir = self._create_mock_project("pnpm_app", {"pnpm-lock.yaml": ""})
        mgr_pnpm, lock_pnpm = pm.detect_package_manager(pnpm_dir)
        self.assertEqual(mgr_pnpm, "pnpm")
        self.assertEqual(lock_pnpm, "pnpm-lock.yaml")

        # yarn
        yarn_dir = self._create_mock_project("yarn_app", {"yarn.lock": ""})
        mgr_yarn, lock_yarn = pm.detect_package_manager(yarn_dir)
        self.assertEqual(mgr_yarn, "yarn")

        # poetry
        poetry_dir = self._create_mock_project("poetry_app", {"poetry.lock": ""})
        mgr_poetry, _ = pm.detect_package_manager(poetry_dir)
        self.assertEqual(mgr_poetry, "poetry")

    def test_command_builder_security(self):
        """Test CommandBuilder argument list generation and command injection rejection."""
        builder = CommandBuilder(config=self.config)

        # Valid commands
        cmd_npm = builder.build_command("npm", "axios", is_dev=False)
        self.assertEqual(cmd_npm, ["npm", "install", "axios"])

        cmd_dev = builder.build_command("npm", "typescript", is_dev=True)
        self.assertEqual(cmd_dev, ["npm", "install", "-D", "typescript"])

        cmd_pip = builder.build_command("pip", "pandas", package_version="1.5.0")
        self.assertEqual(cmd_pip, ["python", "-m", "pip", "install", "pandas==1.5.0"])

        # Injection Rejection
        with self.assertRaises(UnsafePackageNameError):
            builder.build_command("npm", "axios; rm -rf /")

        with self.assertRaises(UnsafePackageNameError):
            builder.build_command("npm", "axios && echo hacked")

    def test_dependency_resolver_and_verifier(self):
        """Test DependencyResolver detecting pre-installed packages and DependencyVerifier."""
        proj_dir = self._create_mock_project("node_app", {
            "package.json": '{"dependencies": {"express": "^4.18.0"}}'
        })

        resolver = DependencyResolver()
        installed, ver = resolver.check_existing_dependency(proj_dir, "express")
        self.assertTrue(installed)
        self.assertEqual(ver, "^4.18.0")

        verifier = DependencyVerifier()
        is_verified, evidence = asyncio.run(verifier.verify_installation(proj_dir, "express", "npm"))
        self.assertTrue(is_verified)
        self.assertTrue(evidence["config_updated"])

    def test_end_to_end_install_dependency_already_installed(self):
        """Test InstallProjectDependencyCapability returning early when dependency already exists."""
        p_path = self._create_mock_project("installed_app", {
            "package.json": '{"name":"installed_app","dependencies":{"axios":"^1.0.0"}}'
        })

        res: InstallDependencyResult = asyncio.run(self.capability.execute({
            "project_path": p_path,
            "project_name": "installed_app",
            "package_name": "axios",
        }))

        self.assertEqual(res.status, DependencyInstallState.COMPLETED.value)
        self.assertEqual(res.installed_version, "^1.0.0")
        self.assertEqual(res.verification_status, "verified")

        # Verify EventBus events published
        published = [call[0][0] for call in self.bus.publish.call_args_list]
        self.assertIn("capability_started", published)
        self.assertIn("project_analysis_started", published)
        self.assertIn("package_manager_detected", published)
        self.assertIn("dependency_check_started", published)
        self.assertIn("capability_completed", published)


if __name__ == "__main__":
    unittest.main()

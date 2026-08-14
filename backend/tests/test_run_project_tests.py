"""
Repository-wide test discovery runner for run_project_tests capability.
"""

import unittest

try:
    from capabilities.developer.run_project_tests.tests.test_run_project_tests import TestRunProjectTests
except ImportError:
    from backend.capabilities.developer.run_project_tests.tests.test_run_project_tests import TestRunProjectTests

if __name__ == "__main__":
    unittest.main()

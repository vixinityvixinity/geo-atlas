#!/usr/bin/env python3
"""Run every 08_Tools test. Exit code 0 means all passed.

    python 08_Tools/run_tests.py            # unit tests and the workspace gate
    python 08_Tools/run_tests.py --unit     # unit tests only (no workspace needed)
"""
import sys
import unittest
from pathlib import Path

tests = Path(__file__).resolve().parent / "tests"
sys.path.insert(0, str(tests))
sys.path.insert(0, str(tests.parent))

pattern = "test_*.py"
loader = unittest.TestLoader()
suite = loader.discover(str(tests), pattern=pattern, top_level_dir=str(tests))
if "--unit" in sys.argv:
    suite = unittest.TestSuite(t for t in suite if "test_workspace" not in str(t))
result = unittest.TextTestRunner(verbosity=2 if "-v" in sys.argv else 1).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)

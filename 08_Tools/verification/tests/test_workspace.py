"""Gate test over the real TGeo Atlas workspace (the folder that holds 08_Tools).

Skipped when no Core dataset is present, so the unit tests still run on a bare copy.
Fails on any error finding. Warnings are compared with tests/workspace-baseline.json:
a warning that is not in the baseline fails, so new problems are caught while
known, accepted ones do not block other agents.
"""
import unittest

import helpers  # noqa: F401  (sets sys.path)

from tgeo_tools.loader import DEFAULT_WORKSPACE, discover_core
from tgeo_tools.report import ERROR
from tgeo_tools.workspace import full_report, read_baseline, warning_keys


class WorkspaceGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not discover_core(DEFAULT_WORKSPACE):
            raise unittest.SkipTest(f"no Core dataset under {DEFAULT_WORKSPACE}")
        cls.report, _ = full_report(DEFAULT_WORKSPACE)

    def test_no_errors(self):
        errors = [f for f in self.report.findings if f["severity"] == ERROR]
        self.assertEqual(errors, [], self.report.to_text())

    def test_no_new_warnings(self):
        new = [w for w in warning_keys(self.report, DEFAULT_WORKSPACE) if w not in read_baseline()]
        self.assertEqual(new, [], "New warnings. Fix them, or accept them with: python 08_Tools/tgeo.py baseline")


if __name__ == "__main__":
    unittest.main()

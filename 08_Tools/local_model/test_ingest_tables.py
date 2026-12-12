import unittest
from unittest import mock

import build_candidate as bc
import ingest_tables as t

EXACT = {"match": "exact", "support": "yes"}


def entry(ref, flags=(), check=EXACT):
    row = {"claim_id": "ENRT-" + ref, "provisional_ref": ref, "flags": list(flags)}
    if check:
        row["scan_check"] = check
    return row


class SelectionTest(unittest.TestCase):
    def run_selection(self, rows):
        delta = {"concepts": [{"provisional_id": e["provisional_ref"], "label": {"en": "biome" if e["provisional_ref"] == "B" else "x"}}
                              for e in rows]}
        files = {"candidate-delta.json": delta, "claims-manifest.json": {"claims": rows}}
        with mock.patch.object(bc, "load", lambda path: files[path.name]), mock.patch.object(bc, "OUT", t.Path("out")):
            return t.selection()

    def test_only_exact_supporting_unflagged_or_unnamed_claims_go_to_review(self):
        eligible, held = self.run_selection([
            entry("A"), entry("N", ["record_does_not_name_concept", "number_checked_by_haiku"]),
            entry("P", check={"match": "exact", "support": "partly"}), entry("D", check={"match": "differs", "support": "yes"}),
            entry("U", check=None), entry("C", ["needs_correction_verdict"]), entry("F", ["number_mismatch"]),
            entry("B")])
        self.assertEqual([e["provisional_ref"] for e in eligible], ["A", "N"])
        self.assertEqual({r: h["check"] for r, h in held.items()},
                         {"P": "scan", "D": "scan", "U": "scan", "C": "correction", "F": "flag", "B": "overlap"})


if __name__ == "__main__":
    unittest.main()

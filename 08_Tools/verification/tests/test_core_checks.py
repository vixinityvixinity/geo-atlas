import json
import re
import unittest
from pathlib import Path

from helpers import fixture

from tgeo_tools import core_checks, jsonschema_lite
from tgeo_tools.report import ERROR, WARNING


def codes(manifest, data, severity=ERROR, only=None):
    return core_checks.run_core_checks(manifest, data, only).codes(severity)


class SchemaLiteTests(unittest.TestCase):
    def test_keywords(self):
        schema = {"type": "object", "required": ["a"], "additionalProperties": False,
                  "properties": {"a": {"type": "integer", "minimum": 1}, "b": {"enum": ["x"]},
                                 "c": {"type": "array", "uniqueItems": True, "items": {"type": "string", "pattern": "^G"}}}}
        self.assertEqual(jsonschema_lite.validate({"a": 1, "b": "x", "c": ["G1"]}, schema), [])
        problems = jsonschema_lite.validate({"a": 0, "b": "y", "c": ["G1", "G1", "H"], "d": 1}, schema)
        self.assertEqual(len(problems), 5)
        self.assertTrue(jsonschema_lite.validate({}, schema))
        self.assertTrue(jsonschema_lite.validate(True, {"type": "integer"}))  # bool is not an integer

    def test_ref_and_anyof(self):
        schema = {"definitions": {"id": {"type": "string", "pattern": "^G[0-9]+$"}},
                  "anyOf": [{"$ref": "#/definitions/id"}, {"type": "null"}]}
        self.assertEqual(jsonschema_lite.validate(None, schema), [])
        self.assertEqual(jsonschema_lite.validate("G1", schema), [])
        self.assertTrue(jsonschema_lite.validate("X", schema))


class ValidFixtureTests(unittest.TestCase):
    def test_fixture_is_clean(self):
        manifest, data = fixture()
        report = core_checks.run_core_checks(manifest, data)
        self.assertEqual(report.codes(ERROR), [], report.to_text())
        self.assertEqual(report.codes(WARNING), [], report.to_text())
        self.assertEqual(report.stats["traceability"]["concepts"], {"traced": 3, "total": 4})

    def test_checks_do_not_modify_input(self):
        manifest, data = fixture()
        before = repr(data)
        core_checks.run_core_checks(manifest, data)
        self.assertEqual(repr(data), before)


class SchemaTests(unittest.TestCase):
    def test_bad_record(self):
        m, d = fixture()
        d["concepts"][0]["id"] = "X1"
        d["relationships"][0]["strength"] = 2
        del d["claims"][0]["statement"]
        self.assertEqual(codes(m, d, only={"schema"}).count("record-invalid"), 3)

    def test_missing_collection(self):
        m, d = fixture()
        del d["layout"]
        self.assertIn("collection-missing", codes(m, d, only={"schema"}))

    def test_bad_manifest_visibility(self):
        m, d = fixture()
        m["default_relationship_visibility"] = ["everything"]
        self.assertIn("manifest-visibility", codes(m, d, only={"schema"}))


class DuplicateTests(unittest.TestCase):
    def test_duplicate_id(self):
        m, d = fixture()
        d["concepts"].append(dict(d["concepts"][1]))
        self.assertIn("duplicate-id", codes(m, d))

    def test_duplicate_alias_and_membership(self):
        m, d = fixture()
        d["id_aliases"].append(dict(d["id_aliases"][0]))
        d["memberships"].append(dict(d["memberships"][4]))
        found = codes(m, d)
        self.assertIn("duplicate-alias", found)
        self.assertIn("duplicate-membership", found)

    def test_possible_duplicate_concept_ignores_case_space_punctuation(self):
        m, d = fixture()
        d["concepts"][3]["aliases"] = ["  sand-DUNE "]
        self.assertIn("possible-duplicate-concept", codes(m, d, WARNING))

    def test_thai_labels_compared(self):
        m, d = fixture()
        d["concepts"][3]["label"]["th"] = "เนิน ทราย"
        self.assertIn("possible-duplicate-concept", codes(m, d, WARNING))

    def test_thai_tone_marks_kept(self):
        self.assertNotEqual(core_checks.normalize_label("ป่า"), core_checks.normalize_label("ปา"))

    def test_symmetric_relationship_reversed_is_duplicate(self):
        m, d = fixture()
        d["relationships"].append({**d["relationships"][1], "id": "R000003", "from": "G000003", "to": "G000004"})
        self.assertIn("duplicate-relationship", codes(m, d, WARNING))

    def test_directed_relationship_reversed_is_not_duplicate(self):
        m, d = fixture()
        d["relationships"].append({**d["relationships"][0], "id": "R000003", "from": "G000003", "to": "G000002"})
        self.assertNotIn("duplicate-relationship", codes(m, d, WARNING))


class ReferenceTests(unittest.TestCase):
    def test_dangling_relationship(self):
        m, d = fixture()
        d["relationships"][0]["to"] = "G999999"
        self.assertIn("dangling-relationship", codes(m, d))

    def test_self_loop(self):
        m, d = fixture()
        d["relationships"][0]["to"] = d["relationships"][0]["from"]
        self.assertIn("relationship-self-loop", codes(m, d))

    def test_category_cycle(self):
        m, d = fixture()
        d["categories"][0]["parents"] = ["cat-aeolian"]
        self.assertIn("category-cycle", codes(m, d))

    def test_navigation_cycle(self):
        m, d = fixture()
        d["navigation"].append({"parent": "G000003", "child": "G000001", "origin": "test"})
        self.assertIn("navigation-cycle", codes(m, d))

    def test_cluster_cycle(self):
        m, d = fixture()
        d["clusters"][0]["parent_cluster"] = "cluster-aeolian"
        self.assertIn("cluster-cycle", codes(m, d))

    def test_primary_category_count(self):
        m, d = fixture()
        d["memberships"][4]["role"] = "primary"
        self.assertIn("primary-category-count", codes(m, d))

    def test_unverified_edge_shown(self):
        m, d = fixture()
        d["relationships"][0]["visibility"] = "verified"
        self.assertIn("unverified-edge-shown", codes(m, d))

    def test_flagged_claim_exposed(self):
        m, d = fixture()
        rel = d["relationships"][1]
        rel.update(visibility="verified", scientific_status="verified")
        self.assertIn("flagged-claim-exposed", codes(m, d))

    def test_unknown_vocabulary(self):
        m, d = fixture()
        d["concepts"][0]["type"] = "planet"
        d["relationships"][0]["type"] = "causes"
        d["assets"][0]["kind"] = "hologram"
        found = codes(m, d)
        for code in ("unknown-concept-type", "unknown-relationship-type", "unknown-asset-kind"):
            self.assertIn(code, found)

    def test_asset_legacy_target(self):
        m, d = fixture()
        d["assets"][1]["legacy_target"]["legacy_id"] = "nowhere"
        self.assertIn("unresolved-legacy-target", codes(m, d))
        m, d = fixture()
        d["assets"][1]["nodes"] = ["G000002"]
        self.assertIn("legacy-target-mismatch", codes(m, d))

    def test_pending_asset_must_not_launch(self):
        m, d = fixture()
        d["assets"][1]["file"] = "guessed.html"
        self.assertIn("unresolved-asset-launchable", codes(m, d))

    def test_missing_spatial_membership(self):
        m, d = fixture()
        d["spatial_memberships"].pop()
        self.assertIn("missing-spatial-membership", codes(m, d))

    def test_isolated_concept_warning(self):
        m, d = fixture()
        d["navigation"] = [n for n in d["navigation"] if n["child"] != "G000004"]
        d["relationships"] = d["relationships"][:1]
        d["claims"] = []
        self.assertIn("isolated-concept", codes(m, d, WARNING))


class TraceabilityTests(unittest.TestCase):
    def test_unknown_source(self):
        m, d = fixture()
        d["concepts"][1]["evidence"][0]["source_id"] = "SRC-Z"
        self.assertIn("unknown-source", codes(m, d))

    def test_page_out_of_range(self):
        m, d = fixture()
        d["concepts"][1]["evidence"][0]["pdf_page"] = 21
        self.assertIn("page-out-of-range", codes(m, d))

    def test_printed_page_mismatch(self):
        m, d = fixture()
        d["concepts"][1]["evidence"][0]["printed_page"] = 99
        self.assertIn("printed-page-mismatch", codes(m, d))

    def test_source_record_without_evidence(self):
        m, d = fixture()
        d["concepts"][1]["evidence"] = []
        self.assertIn("untraced-source-record", codes(m, d))

    def test_verified_without_evidence(self):
        m, d = fixture()
        d["concepts"][0]["review"]["scientific"] = "verified"
        self.assertIn("untraced-verified", codes(m, d))

    def test_claim_without_evidence(self):
        m, d = fixture()
        d["claims"][0]["evidence"] = []
        self.assertIn("untraced-claim", codes(m, d))

    def test_evidence_outside_coverage(self):
        m, d = fixture()
        d["concepts"][1]["evidence"][0].update(pdf_page=9, printed_page=16)
        self.assertIn("evidence-outside-coverage", codes(m, d, WARNING))


class CoverageTests(unittest.TestCase):
    def test_coverage_errors(self):
        m, d = fixture()
        d["coverage"][0]["pdf_pages"] = [3, 40]
        self.assertIn("coverage-page-out-of-range", codes(m, d))
        m, d = fixture()
        d["coverage"][0]["printed_pages"] = [10]
        self.assertIn("printed-pages-length", codes(m, d))
        m, d = fixture()
        d["coverage"][0]["source_id"] = "SRC-Z"
        self.assertIn("unknown-coverage-source", codes(m, d))

    def test_coverage_table(self):
        m, d = fixture()
        rows, summary = core_checks.coverage_table(d)
        self.assertEqual(summary, {"total_pdf_pages": 30, "declared_pages": 2, "cited_pages": 2})
        self.assertEqual(rows[0]["cited_pages"], 2)


class CurrentContractTests(unittest.TestCase):
    """Rules added by the canonical workspace after Core 0.2 was first issued."""

    def test_strength_may_be_null_or_missing(self):
        m, d = fixture()
        d["relationships"][0]["strength"] = None
        del d["relationships"][1]["strength"]
        self.assertEqual(codes(m, d), [])

    def test_exam_relevance_is_an_optional_score(self):
        m, d = fixture()
        d["concepts"][0]["exam_relevance"] = 0.4
        d["concepts"][1]["exam_relevance"] = None
        self.assertEqual(codes(m, d), [])
        d["concepts"][2]["exam_relevance"] = 1.5
        self.assertIn("record-invalid", codes(m, d))

    def test_launchable_asset_file_must_exist(self):
        import tempfile
        from pathlib import Path
        m, d = fixture()
        d["assets"][1].update(status="integrated", file="geolab/lab.html")
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / "src" / "data"
            data_dir.mkdir(parents=True)
            found = core_checks.run_core_checks(m, d, base=data_dir).codes(ERROR)
            self.assertIn("asset-file-missing", found)
            (data_dir.parent / "geolab").mkdir()
            (data_dir.parent / "geolab" / "lab.html").write_text("x", encoding="utf-8")
            self.assertNotIn("asset-file-missing", core_checks.run_core_checks(m, d, base=data_dir).codes(ERROR))


class InverseRelationWordingTests(unittest.TestCase):
    def test_every_directed_type_reads_correctly_from_its_target(self):
        root = Path(__file__).resolve().parents[3]
        vocab = json.loads((root / "04_Website/src/data/vocabulary.json").read_text(encoding="utf-8"))
        ui = (root / "04_Website/src/atlas-ui.js").read_text(encoding="utf-8-sig")
        table = ui.split("const INVERSE_RELATION = {", 1)[1].split("};", 1)[0]
        covered = set(re.findall(r"(\w+):'", table)) | set(vocab.get("relationship_semantics", {}))
        symmetric = {"contrasts_with", "associated_with", "overlaps"}
        self.assertEqual(set(vocab["relationship_types"]) - covered - symmetric, set())


class RelationshipSemanticsTests(unittest.TestCase):
    """Types that declare relationship_semantics are checked for domain, range, evidence and cycles."""

    @staticmethod
    def adopted():
        m, d = fixture()
        d["vocabulary"]["node_types"] = d["vocabulary"]["node_types"] + ["theory"]
        d["vocabulary"]["relationship_types"]["builds_on"] = "later theory to the earlier one it develops from"
        d["vocabulary"]["relationship_semantics"] = {"builds_on": {
            "definition": "A later theory develops from an earlier one (intellectual lineage), not a prerequisite.",
            "symmetric": False, "domain": ["theory"], "range": ["theory"], "label_th": "พัฒนาต่อยอดจาก",
            "inverse_label": "basis for", "requires_evidence": True, "acyclic": True}}
        for cid in ("G000002", "G000004"):
            next(c for c in d["concepts"] if c["id"] == cid)["type"] = "theory"
        d["relationships"].append({**d["relationships"][0], "id": "R000090", "type": "builds_on", "from": "G000002", "to": "G000004"})
        return m, d

    def test_a_declared_type_is_clean_when_it_meets_its_rules(self):
        m, d = self.adopted()
        self.assertEqual(codes(m, d), [])

    def test_endpoint_types_must_sit_in_domain_and_range(self):
        m, d = self.adopted()
        next(c for c in d["concepts"] if c["id"] == "G000004")["type"] = "process"
        self.assertIn("relationship-domain-range", codes(m, d))

    def test_evidence_is_required(self):
        m, d = self.adopted()
        d["relationships"][-1]["evidence"] = []
        self.assertIn("relationship-evidence-required", codes(m, d))

    def test_lineage_must_be_acyclic(self):
        m, d = self.adopted()
        d["relationships"].append({**d["relationships"][-1], "id": "R000091", "from": "G000004", "to": "G000002"})
        self.assertIn("relationship-cycle", codes(m, d))

    def test_bad_declaration_is_reported(self):
        m, d = self.adopted()
        d["vocabulary"]["relationship_semantics"]["builds_on"]["domain"] = ["planet"]
        d["vocabulary"]["relationship_semantics"]["ghost"] = {**d["vocabulary"]["relationship_semantics"]["builds_on"], "domain": ["theory"]}
        found = codes(m, d)
        self.assertIn("semantics-node-type", found)
        self.assertIn("semantics-for-unknown-type", found)

    def test_types_without_semantics_are_unchanged(self):
        m, d = fixture()
        d["relationships"][0]["evidence"] = []
        self.assertNotIn("relationship-evidence-required", codes(m, d))
        self.assertNotIn("relationship-domain-range", codes(m, d))

    def test_core_vocabulary_declares_the_adopted_types(self):
        root = Path(__file__).resolve().parents[3] / "03_Atlas_Core" / "data" / "vocabulary.json"
        vocab = json.loads(root.read_text(encoding="utf-8"))
        for name in ("explains", "builds_on", "counteracts"):
            self.assertIn(name, vocab["relationship_types"])
            spec = vocab["relationship_semantics"][name]
            self.assertFalse(spec["symmetric"])
            self.assertTrue(set(spec["domain"] + spec["range"]) <= set(vocab["node_types"]))
        self.assertTrue(vocab["relationship_semantics"]["builds_on"]["acyclic"])

    def test_node_type_definitions_must_cover_exactly_the_node_types(self):
        m, d = fixture()
        d["vocabulary"]["node_type_definitions"] = {t: "A defined kind of thing used in this test." for t in d["vocabulary"]["node_types"]}
        self.assertNotIn("node-type-undefined", codes(m, d))
        del d["vocabulary"]["node_type_definitions"][d["vocabulary"]["node_types"][0]]
        d["vocabulary"]["node_type_definitions"]["planet"] = "A body orbiting a star, which is not a node type."
        d["vocabulary"]["node_type_definitions"][d["vocabulary"]["node_types"][1]] = "short"
        found = codes(m, d)
        for code in ("node-type-undefined", "node-type-definition-unknown", "node-type-definition-short"):
            self.assertIn(code, found)

    def test_core_vocabulary_defines_every_node_type(self):
        root = Path(__file__).resolve().parents[3] / "03_Atlas_Core" / "data" / "vocabulary.json"
        vocab = json.loads(root.read_text(encoding="utf-8"))
        self.assertEqual(sorted(vocab["node_type_definitions"]), sorted(vocab["node_types"]))
        self.assertTrue(all(len(t) >= 20 for t in vocab["node_type_definitions"].values()))


if __name__ == "__main__":
    unittest.main()

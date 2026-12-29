import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from commons_engine import DataError, Engine, digest, encode, parse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from context import explain, load_registry, project
from fixture import A, B, C, D, ROOT, SCENARIO, FRAME, build
from offline import demonstrate


class ContextTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.rows, self.doc = build(self.root)
        self.engine = Engine.open(self.root / "package")

    def rebuild(self):
        return project(self.rows, self.doc["evidence"], ["method"], "0.1.0")[0]

    def test_replay(self):
        original = encode(self.doc)
        self.rows = dict(reversed(list(self.rows.items())))
        self.assertEqual(original, encode(self.rebuild()))
        demo = demonstrate(self.root / "package")
        old, new = demo["old"], demo["new"]
        self.assertEqual(old["observation"], new["observation"])
        self.assertEqual(old["workload"], new["workload"])
        self.assertEqual(old["workflow"]["population"], A)
        self.assertEqual(new["workflow"]["population"], B)
        self.assertTrue(all(r["value"] for r in old["atlas"]))
        self.assertIsNone(new["atlas"][4]["value"])
        self.assertEqual(original, (self.root / "package/knowledge.json").read_bytes())

    def test_ambiguity(self):
        with self.assertRaises(DataError):
            self.engine.run("lookup", id="X1")
        self.assertEqual(self.engine.run("search", query="X1")["value"], [B, A])
        links = self.engine.run("successors", id=A)["value"]
        self.assertEqual([x["link"]["id"] for x in links], [B, C])
        self.assertFalse(self.engine.run("successors", id=B)["value"])

    def test_dimensions(self):
        for dim in SCENARIO:
            scenario = SCENARIO.copy()
            del scenario[dim]
            missing = explain(self.engine, A, **scenario)
            self.assertEqual(missing[dim]["state"], "unresolved")
            scenario[dim] = 200 if dim == "day" else "novice"
            result = explain(self.engine, A, **scenario)
            self.assertEqual(result[dim]["state"], "contradicted")
            self.assertEqual(sum(r["state"] == "matched" for r in result.values()), 5)
            self.assertIn(A, result[dim]["result"]["trace"][0]["evidence"])
        self.assertEqual(explain(self.engine, B, **SCENARIO)["assistive"]["state"], "unresolved")
        with self.assertRaises(DataError):
            self.engine.run("window", id=A, day=True)

    def test_units_and_population(self):
        self.assertEqual(self.engine.run("size", id=A, basis="sales", count=20)["value"], "incompatible")
        for frame, low, high, value in [(FRAME, 9, 21, "within"), (FRAME, 10, 20, "equal"),
                                        ("other", 21, 25, "unknown"), (FRAME, 7, 7, "invalid")]:
            result = self.engine.run("overlap", id=A, frame=frame, low=low, high=high)
            self.assertEqual(result["value"], value)
        with self.assertRaises(DataError):
            self.engine.run("sum", left=A, right=B)

    def test_bad_graph(self):
        for change in [dict(parent=C), dict(successors=[A], mapping="exact"),
                       dict(parent="e5" * 16), dict(mapping="split", successors=[C])]:
            saved = deepcopy(self.rows[B])
            self.rows[B].update(change)
            with self.assertRaises(ValueError):
                self.rebuild()
            self.rows[B] = saved
        self.doc["records"].append(self.doc["records"][0])
        with self.assertRaises(DataError):
            Engine(self.doc)

    def test_binding_and_shard(self):
        selected = {k: digest(encode(v)) for k, v in self.rows.items()}
        registry = self.root / "entities"
        schema = ROOT / "schemas/domain/entity.json"
        for invalid in [{}, dict(selected, **{B: "0" * 64})]:
            with self.assertRaises(ValueError):
                load_registry(registry, schema, invalid)
        (registry / (A + ".json")).write_bytes(encode(self.rows[A]))
        with self.assertRaises(ValueError):
            load_registry(registry, schema, selected)
        with self.assertRaises(DataError):
            parse(b'{"id":1,"id":2}')

    def test_modified_attachment(self):
        (self.root / "package/registry.json").write_bytes(b"{}")
        with self.assertRaises(DataError):
            Engine.open(self.root / "package")

    def test_missing_selected_row(self):
        selected = {k: digest(encode(v)) for k, v in self.rows.items()}
        registry = self.root / "entities"
        (registry / D[:2] / (D + ".json")).rename(self.root / "omitted")
        with self.assertRaisesRegex(ValueError, "missing selected"):
            load_registry(registry, ROOT / "schemas/domain/entity.json", selected)

    def test_scoped_codes(self):
        for change in [dict(code="x1"), dict(owner="test/jobs"), dict(edition="old")]:
            saved = deepcopy(self.rows[C])
            self.rows[C]["values"].update(change)
            with self.assertRaises(ValueError):
                self.rebuild()
            self.rows[C] = saved

    def test_offline_withholding(self):
        package = self.root / "package"
        for state in ("withdrawn", "refuted", "conflicting", "insufficient", "unknown", "inapplicable"):
            self.doc["evidence"][A]["status"] = state
            (package / "knowledge.json").write_bytes(encode(self.doc))
            demo = demonstrate(package)
            self.assertEqual(demo["old"]["withheld"], A)
            self.assertNotIn("workflow", demo["old"])
            self.assertEqual(demo["new"]["workflow"]["population"], B)
        self.doc["evidence"][A]["status"] = "provisional"
        self.doc["records"][0]["facts"]["active"]["value"] = False
        (package / "knowledge.json").write_bytes(encode(self.doc))
        self.assertEqual(demonstrate(package)["old"]["withheld"], A)

    def test_inconsistent_projection(self):
        self.doc["records"][0]["facts"]["minimum"]["value"] = 15
        (self.root / "package/knowledge.json").write_bytes(encode(self.doc))
        with self.assertRaisesRegex(ValueError, "inconsistent projection"):
            demonstrate(self.root / "package")

    def test_revision(self):
        before = encode(self.rows[C])
        self.rows[A]["aliases"].append(self.rows[A]["label"])
        self.rows[A]["label"] = "Retired group"
        self.rows[A]["values"]["active"] = False
        new_id = "e5" * 16
        self.rows[new_id] = dict(deepcopy(self.rows[C]), id=new_id, label="Additional group")
        self.rows[new_id]["values"]["code"] = "X4"
        doc = self.rebuild()
        doc["rules"]["operations"]["additional"] = deepcopy(doc["rules"]["operations"]["device"])
        engine = Engine(doc)
        self.assertTrue(engine.run("additional", id=new_id, device="keyboard")["value"])
        self.assertEqual(engine.run("lookup", id="Old operators")["value"]["id"], A)
        self.assertIn(A, engine.run("eligible", **SCENARIO)["value"]["excluded"])
        self.assertEqual(encode(self.rows[C]), before)
        self.assertEqual(self.engine.run("lookup", id=A)["value"]["label"], "Old operators")
        doc["evidence"][A]["status"] = "withdrawn"
        self.assertIsNone(Engine(doc).run("device", id=A, device="keyboard")["value"])
        self.assertIsNone(self.engine.identity["approval"])

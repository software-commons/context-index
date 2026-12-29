"""Real-data expectations and isolated mutation controls. No trust is issued."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

from commons_engine import DataError, Engine, digest, encode, package_bytes
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from client import conditions, demonstrate
from oracles import cases
from product import ROOT, inventory, project


class ProductTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.keys = inventory(ROOT)
        cls.doc, cls.rich = project(cls.rows, cls.keys, digest(encode(cls.rows)), "1.0.0")
        cls.engine = Engine(cls.doc)

    def test_reference_outcomes(self):
        results = cases(self.doc, self.keys)
        for item in results:
            with self.subTest(inputs=item["inputs"], operation=item["operation"]):
                actual = self.engine.run(item["operation"], **item["inputs"])
                expect = item["expect"]
                self.assertEqual(actual["status"], expect["status"])
                self.assertEqual(digest(encode(actual["value"])),
                                 expect.get("sha256", digest(encode(expect.get("value")))))
                self.assertTrue(actual["trace"][0]["evidence"])
                self.assertTrue(actual["explanation"])
        self.assertEqual({r["operation"] for r in results}, set(self.engine.describe()["operations"]))

    def test_edition_and_missing_inputs(self):
        with self.assertRaises(DataError):
            self.engine.run("lookup", id="04")
        for name, kwargs in [("days", {}), ("speed", {"speed": True}),
                             ("sum", {}), ("effective", {"day": "today"})]:
            with self.assertRaises(DataError):
                self.engine.run(name, id=self.keys["study-0"], **kwargs)
        with self.assertRaises(ValueError):
            conditions(self.engine, "ci01-delay", {"effective": {"day": 20170231}})
        result = conditions(self.engine, "study-0", {"assistive": {}, "geography": {"geography": "US"}})
        self.assertEqual([v["condition"] for v in result.values()], ["unresolved"] * 2)

    def test_open_and_overlap(self):
        for lo, hi, expected in [(0, 500, "disjoint"), (499, 501, "partial"), (500, 501, "contains")]:
            answer = self.engine.run("overlap", id="SUSB-annual-09", lower=lo, upper=hi,
                                     frame="SUSB-2017-enterprise-employment")
            self.assertEqual(answer["value"], expected)
            self.assertEqual(answer["status"], "unqualified")

    def test_closed_selection(self):
        refs = [row["claim"] for row in self.rows.values()]
        with self.assertRaisesRegex(ValueError, "Unselected"):
            inventory(ROOT, {"claims": refs[:-1]})

    def test_replay_and_integrity(self):
        reordered = dict(reversed(list(self.rows.items())))
        doc, rich = project(reordered, self.keys, self.doc["source"], self.doc["edition"])
        self.assertEqual(encode(doc), encode(self.doc))
        self.assertEqual(rich, self.rich)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "context.zip"
            target.write_bytes(package_bytes(doc, {"context.json": rich}))
            before = target.read_bytes()
            result = demonstrate(target)
            self.assertEqual(before, target.read_bytes())
            self.assertIsNone(result["identity"]["approval"])
            self.assertEqual(result["atlas"]["novice"]["days"]["condition"], "contradicted")
            self.assertEqual(result["atlas"]["threshold"]["days"]["condition"], "matched")
            self.assertEqual(result["atlas"]["threshold"]["assistive"]["condition"], "unresolved")
            self.assertEqual(len(result["replay"]["2010"]["developer"]["successors"]), 2)
            with self.assertRaises(DataError):
                package_bytes(doc, {"context.json": rich + b" "})

    def test_withdrawal(self):
        original = self.engine.run("device", id="study-0", device="modified-GTU-0077")
        self.assertTrue(original["value"])
        self.assertIn(self.keys["study-1"], original["trace"][0]["evidence"])
        for state in ("withdrawn", "conflicting", "refuted", "insufficient"):
            doc = deepcopy(self.doc)
            doc["evidence"][self.keys["study-1"]]["status"] = state
            result = Engine(doc).run("device", id="study-0", device="modified-GTU-0077")
            self.assertIsNone(result["value"])
            self.assertNotEqual(result["status"], "qualified")
        self.assertIsNone(self.engine.identity["approval"])

    def test_unsupported_conditions(self):
        for name, value in [("speed", -1), ("days", -1), ("device", "unspecified"), ("setting", "")]:
            answer = self.engine.run(name, id="study-0", **{name: value})
            self.assertIsNone(answer["value"])
        self.assertIsNone(self.engine.run("geography", id="ci01-state-ca", geography="CA")["value"])
        self.assertIsNone(self.engine.run("assistive", id="study-2", assistive="AAC")["value"])

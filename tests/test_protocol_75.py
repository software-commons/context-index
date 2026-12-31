"""Regression checks against the exact historical plans and the proposed notes."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

from commons_engine import Engine, digest, encode, parse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from client import checklist
from decision import HELD_CLAIMS
from product import ROOT, read, resolve


class NoteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader, files = Engine.open_product(ROOT / "knowledge")
        cls.rich = parse(files["context.json"])
        cls.doc = read(ROOT / "knowledge/knowledge.json")
        cls.ids = sorted(name[2:] for name, _ in HELD_CLAIMS)

    def test_held_notes_and_successors(self):
        self.assertEqual(len(self.ids), 2)
        for uid in self.ids:
            with self.subTest(uid=uid):
                row = self.rich[uid]
                old = resolve(ROOT, row["claim"])
                self.assertIn((old["id"], old["revision"]), HELD_CLAIMS)
                new = resolve(ROOT, dict(row["claim"], revision=2))
                self.assertEqual(old["limitations"], row["limitations"])
                self.assertEqual(parse(old["value"].encode()), row["data"])
                self.assertEqual({k for k in old.keys() | new.keys() if old.get(k) != new.get(k)},
                                 {"revision", "limitations", "value"})
                note, = new["limitations"]
                self.assertEqual(parse(new["value"].encode()), dict(row["data"], limitations=note))
                self.assertIn("several times a day", note)
                self.assertIn("new to all three", note)
                self.assertIn("other assistive devices remain unclear", note)
                lookup = self.reader.run("lookup", id=uid)
                plan = parse(lookup["value"]["facts"]["plan"]["value"].encode())
                self.assertEqual(plan["claim_sha256"], digest(encode(old)))
                self.assertIn("Experience and recruitment unknown", plan["manual"])
                result = checklist(self.reader, uid, {})
                self.assertEqual(result["manual"], plan["manual"])
                self.assertNotEqual(result["manual"], note)
                self.assertTrue(set(self.ids) <= {k for item in result["manual_evidence"]
                                                  for k in item["evidence"]})
                with self.assertRaisesRegex(ValueError, "Unrecognized"):
                    checklist(self.reader, uid, {"prior-experience": True})
                self.assertIsNone(self.reader.run("attribute", id=uid,
                                                  term="prior-experience", present=False)["value"])

    def test_withdraw_either_side(self):
        for uid in self.ids:
            copy = deepcopy(self.doc)
            copy["evidence"][uid]["status"] = "withdrawn"
            reader = Engine(copy)
            for key in self.ids:
                with self.subTest(withdraw=uid, query=key):
                    self.assertIsNone(checklist(reader, key, {}).get("manual"))

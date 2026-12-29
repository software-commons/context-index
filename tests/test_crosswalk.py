"""Synthetic direction and dispute controls, outside the selected graph."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from crosswalk import check


class Direction(unittest.TestCase):
    def test_relation_types(self):
        link = dict(code="b", split=False, merged=False)
        old = dict(scheme="toy", owner="example", key="a", code="a", edition="1",
                   successors=["b"], links=[link])
        new = dict(old, key="b", code="b", edition="2", successors=[], links=[])
        rows = {d["key"]: dict(data=d, kind="industry") for d in (old, new)}
        for meaning in ("exact", "broader", "narrower", "partial", "unknown"):
            link["meaning"] = meaning
            self.assertEqual(check(rows), 1)
        for change in [dict(meaning="disputed"), dict(meaning="exact", split=True),
                       dict(split=False, merged=True), dict(merged=False, code="c")]:
            link.update(change)
            with self.assertRaises(ValueError):
                check(rows)
        link.update(code="b")
        new["edition"] = "1"
        with self.assertRaises(ValueError):
            check(rows)
        for state in ("unmapped", "unknown", "disputed"):
            old.update(links=[], successors=[], mapping=state)
            self.assertEqual(check(rows), 0)

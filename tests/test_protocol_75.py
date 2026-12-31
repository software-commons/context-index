"""Regression checks against the exact historical plans and the proposed notes."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

from commons_engine import Engine, digest, encode, parse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from client import checklist
from decision import HELD_CLAIMS
from product import ROOT, read, resolve
from registry import check_protocol_75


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


class CorrectionTests(unittest.TestCase):
    """Exercise the domain join with in-memory events after SCES structural checks."""

    def setUp(self):
        self.ids = sorted(name[2:] for name, _ in HELD_CLAIMS)
        self.old = {uid: dict(kind="claim", id="c-" + uid, revision=1) for uid in self.ids}
        self.historical = {uid: dict(claim=ref) for uid, ref in self.old.items()}
        self.rows = {uid: dict(claim=dict(ref, revision=2)) for uid, ref in self.old.items()}
        self.previous = {}
        self.records = {}
        self.latest = {}
        for uid, ref in self.old.items():
            before = dict(kind="disposition", id="state-" + ref["id"], revision=3)
            self.previous[uid] = dict(target=ref, verification="invalidated")
            self.records[before["id"], 3] = self.previous[uid]
            for claim in (ref, self.rows[uid]["claim"]):
                self.records[claim["id"], claim["revision"]] = resolve(ROOT, claim)
            self.latest["claim", ref["id"], 1] = dict(
                evidence="superseded", successor=dict(self.rows[uid]["claim"]), replaces=before)
            self.latest["claim", ref["id"], 2] = dict(evidence="supported")
        path = "sces/releases/context-v1-0-0/qualification.json"
        self.extra = next(ref for ref in read(ROOT / path)["claims"] if ref not in self.old.values())
        self.notice = dict(report=dict(path=path, sha256=digest((ROOT / path).read_bytes())),
                           affected=list(self.old.values()))
        self.evidence = Mock(dispositions=self.latest)
        self.evidence.resolve.side_effect = lambda ref, kind: self.records[ref["id"], ref["revision"]]
        self.evidence.record_digest.side_effect = lambda key: digest(encode(self.records[key[1:]]))
        self.evidence.check_advisories.return_value = {"context-v1-0-0"}
        self.evidence.json_file.return_value = self.notice

    def test_complete_and_broader_notice(self):
        left, right = self.old.values()
        for affected in ([left, right], [right, left], [right, self.extra, left]):
            with self.subTest(affected=affected):
                self.notice["affected"] = affected
                check_protocol_75(self.evidence, {})
                check_protocol_75(self.evidence, self.rows)

    def test_historical_replay_and_unrelated_release(self):
        for uid in self.ids:
            self.latest["claim", "c-" + uid, 1] = dict(evidence="supported")
        for withdrawn in (set(), {"other-release"}):
            self.evidence.check_advisories.return_value = withdrawn
            check_protocol_75(self.evidence, self.historical)
            check_protocol_75(self.evidence, {})
            for uid in self.ids:
                check_protocol_75(self.evidence, {uid: self.historical[uid]})
            with self.assertRaisesRegex(ValueError, "Missing protocol 75 advisory"):
                check_protocol_75(self.evidence, self.rows)
        self.evidence.json_file.assert_not_called()

    def test_omit_and_stage_either_side_independently(self):
        for uid in self.ids:
            event = self.latest["claim", "c-" + uid, 1]
            for pending in (dict(evidence="supported"), dict(evidence="insufficient", verification="invalidated")):
                with self.subTest(uid=uid, pending=pending), patch.dict(event, pending, clear=True):
                    self.evidence.check_advisories.return_value = set()
                    check_protocol_75(self.evidence, {})
                    self.evidence.check_advisories.return_value = {"context-v1-0-0"}
                    check_protocol_75(self.evidence, {})
                    with self.assertRaisesRegex(ValueError, "successor"):
                        check_protocol_75(self.evidence, self.rows)

    def test_check_immutable_notice_before_either_successor(self):
        for uid in self.ids:
            self.latest["claim", "c-" + uid, 1] = dict(evidence="insufficient", verification="invalidated")
        self.evidence.check_advisories.return_value = set()
        check_protocol_75(self.evidence, {})
        self.evidence.check_advisories.return_value = {"context-v1-0-0"}
        for ref in self.old.values():
            with self.subTest(ref=ref), self.assertRaisesRegex(ValueError, "scope"):
                self.notice["affected"] = [self.extra, ref]
                check_protocol_75(self.evidence, {})
        self.notice["affected"] = [self.extra, *self.old.values()]
        check_protocol_75(self.evidence, {})

    def test_advisory_requires_both_originals_and_exact_report(self):
        left, right = self.old.values()
        for rows in ({}, self.rows):
            for affected in ([], [left], [right], [self.extra], [self.extra, right],
                             [left, dict(right, revision=2)], [dict(left, kind="source"), right]):
                with self.subTest(affected=affected, admitted=len(rows)), self.assertRaisesRegex(
                        ValueError, "scope"):
                    self.evidence.json_file.return_value = dict(self.notice, affected=affected)
                    check_protocol_75(self.evidence, rows)
            for change in (dict(sha256="0" * 64), dict(path="sces/releases/other/qualification.json")):
                with self.subTest(change=change), self.assertRaisesRegex(ValueError, "scope"):
                    report = dict(self.notice["report"], **change)
                    self.evidence.json_file.return_value = dict(self.notice, report=report)
                    check_protocol_75(self.evidence, rows)

    def test_partial_direct_and_crossed_replacements(self):
        for uid, other in (self.ids, self.ids[::-1]):
            for partial in ({other: self.rows[other]}, {uid: self.historical[uid], other: self.rows[other]}):
                with self.subTest(missing=uid), self.assertRaisesRegex(ValueError, "replacement"):
                    check_protocol_75(self.evidence, partial)
            event = self.latest["claim", "c-" + uid, 1]
            for target, changes, error in (
                (event, dict(successor=self.rows[other]["claim"]), "successor"),
                (event, dict(successor=dict(self.rows[uid]["claim"], revision=3)), "successor"),
                (self.previous[uid], dict(verification="independently-reviewed"), "invalidation"),
                (self.previous[uid], dict(target=self.old[other]), "invalidation"),
                (self.records["c-" + uid, 1], dict(predicate="classification"), "identity"),
                (self.records["c-" + uid, 2], dict(subject="e-" + other), "identity"),
                (self.records["c-" + uid, 2], dict(scope={}), "scope"),
                (self.records["c-" + uid, 2], dict(statement="Changed"), "revision 2"),
                (self.latest["claim", "c-" + uid, 2], dict(evidence="superseded"), "mapping"),
            ):
                with self.subTest(uid=uid, changes=changes), patch.dict(target, changes):
                    for rows in ({}, self.rows):
                        with self.assertRaisesRegex(ValueError, error):
                            check_protocol_75(self.evidence, rows)

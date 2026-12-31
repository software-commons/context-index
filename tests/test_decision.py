"""Review record consistency on temporary fixtures only. No authority is granted."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
import warnings
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import decision


def digest(data):
    return sha256(data).hexdigest()


class DecisionTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.archive = self.root / "fixture.zip"
        self.now = datetime.now(timezone.utc)
        self.ledger = "qualification/candidate.json"
        self.credit = "ATTRIBUTION.md"
        self.file = self.root / self.credit
        self.file.write_bytes(b"example credits")
        (self.root / "qualification").mkdir()
        self.state = dict(identity=dict(source="fixture"), policy="example", published=False,
                          selection=digest(b"fixture"),
                          bindings={"fixture": {"claim": {"kind": "claim", "id": "c-fixture", "revision": 1}}},
                          earliest_recheck=(self.now + timedelta(days=1)).isoformat(),
                          artifacts={self.credit: digest(self.file.read_bytes())})
        self.prepare()

    def prepare(self):
        raw = json.dumps(self.state).encode()
        (self.root / self.ledger).write_bytes(raw)
        self.pack({self.ledger: raw, self.credit: self.file.read_bytes()})

    def pack(self, content):
        with ZipFile(self.archive, "w") as kit:
            for name, raw in content.items():
                kit.writestr(name, raw)

    def fixture(self, **changes):
        # Deliberately pin even mismatched artifacts to isolate the consistency checks.
        record = dict(role="technical", execution="fixture-a", decision="pass", published=False,
                      archive=digest(self.archive.read_bytes()), ledger=digest((self.root / self.ledger).read_bytes()),
                      source="fixture", policy="example", completed_at=self.now.isoformat(),
                      scope="synthetic test only")
        record.update(changes)
        return json.dumps(record).encode()

    def check(self, raw):
        return decision.check(self.root, raw, digest(raw), self.archive)

    def test_held_selection_and_each_unresolved_binding(self):
        root = Path(__file__).resolve().parents[1]
        state = json.loads((root / self.ledger).read_bytes())
        self.assertEqual(state["selection"], decision.HELD_SELECTION)
        self.assertEqual(len(decision.HELD_CLAIMS), 2)
        with self.assertRaisesRegex(ValueError, "on hold"):
            decision.check_selected_revisions(state)
        self.state["selection"] = decision.HELD_SELECTION
        self.prepare()
        with self.assertRaisesRegex(ValueError, "on hold"):
            self.check(self.fixture())
        self.state["selection"] = digest(b"another selection")
        for name, rev in sorted(decision.HELD_CLAIMS):
            key = name[2:]
            ref = state["bindings"][key]["claim"]
            self.assertEqual(ref, {"kind": "claim", "id": name, "revision": rev})
            self.state["bindings"] = {key: {"claim": ref}}
            self.prepare()
            for role in ("scientific", "technical"):
                with self.subTest(claim=name, role=role), self.assertRaisesRegex(ValueError, "protocol 75"):
                    self.check(self.fixture(role=role))

    def test_invalid_selection_references(self):
        for value in (None, False, " ", "?" * 64, "A" * 64):
            with self.subTest(selection=value), self.assertRaises(ValueError):
                decision.check_selected_revisions(dict(self.state, selection=value))
        ref = self.state["bindings"]["fixture"]["claim"]
        for value in (None, {}, [], {"fixture": None}, {"fixture": {}},
                      {"alias": {"claim": ref}}, {"fixture": {"claim": dict(ref, kind="source")}},
                      *({"fixture": {"claim": dict(ref, revision=bad)}} for bad in (1.0, True, "1", None, -1, 0))):
            with self.subTest(bindings=value), self.assertRaises(ValueError):
                decision.check_selected_revisions(dict(self.state, bindings=value))

    def test_matching_records(self):
        technical = self.check(self.fixture())
        science = self.check(self.fixture(role="scientific", execution="fixture-b"))
        self.assertFalse(technical["published"])
        decision.check_pair(science, technical)
        with self.assertRaises(ValueError):
            decision.check_pair(technical, science)
        for mismatch in (dict(execution="fixture-b"), dict(archive="other"), dict(ledger="other")):
            with self.subTest(mismatch=mismatch), self.assertRaises(ValueError):
                decision.check_pair(science, dict(technical, **mismatch))

    def test_uuid_aliases_and_opaque_ids(self):
        uid = "00112233-4455-6677-8899-aabbccddeeff"
        science = self.check(self.fixture(role="scientific", execution=uid))
        for alias in (uid.upper(), uid.replace("-", ""), "{" + uid + "}",
                      "urn:uuid:" + uid, "URN:UUID:" + uid.upper(), "{" + uid.upper() + "}"):
            with self.subTest(alias=alias), self.assertRaises(ValueError):
                decision.check_pair(science, self.check(self.fixture(execution=alias)))
        decision.check_pair(science, self.check(self.fixture(execution=uid[:-1] + "0")))
        opaque = self.check(self.fixture(role="scientific", execution="run-A"))
        decision.check_pair(opaque, self.check(self.fixture(execution="run-a")))

    def test_mixed_kits(self):
        ledger = (self.root / self.ledger).read_bytes()
        credit = self.file.read_bytes()
        for content in ({self.ledger: b"{}", self.credit: credit},
                        {self.ledger: ledger, self.credit: b"previous credits"},
                        {self.ledger: ledger}, {self.credit: credit}):
            self.pack(content)
            with self.subTest(files=list(content)), self.assertRaises(ValueError):
                self.check(self.fixture())

    def test_duplicate_member(self):
        with warnings.catch_warnings(), ZipFile(self.archive, "a") as kit:
            warnings.simplefilter("ignore", UserWarning)
            kit.writestr(self.credit, self.file.read_bytes())
        with self.assertRaises(ValueError):
            self.check(self.fixture())

    def test_changed_checkout(self):
        self.file.write_bytes(b"edited")
        with self.assertRaises(ValueError):
            self.check(self.fixture())

    def test_execution_id_and_ambiguity(self):
        for execution in ("", " ", "fixture-a ", None, True, 3, ["fixture-a"],
                          "a\nb", "a\tb", "a\x00b", "a\u200bb", "a\u2028b",
                          "00000000-0000-0000-0000-000000000000", "urn:uuid:missing"):
            with self.subTest(execution=execution), self.assertRaises(ValueError):
                self.check(self.fixture(execution=execution))
        for extra in (b'"decision":"fail"', b'"metadata":{"a":1,"a":2}'):
            with self.subTest(field=extra), self.assertRaises(ValueError):
                self.check(b"{" + extra + b"," + self.fixture()[1:])

    def test_digest_scope_and_time(self):
        with self.assertRaises(ValueError):
            decision.check(self.root, self.fixture(), "other", self.archive)
        for change in (dict(archive="other"), dict(ledger="other"), dict(policy="other"),
                       dict(source="other"), dict(published=True), dict(decision="fail"),
                       dict(completed_at=(self.now + timedelta(days=1)).isoformat()),
                       dict(completed_at=self.now.replace(tzinfo=None).isoformat())):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.check(self.fixture(**change))
        self.state["earliest_recheck"] = self.now.isoformat()
        self.prepare()
        with self.assertRaises(ValueError):
            self.check(self.fixture())

    def test_project_credits_are_bound(self):
        root = Path(__file__).resolve().parents[1]
        ledger = json.loads((root / self.ledger).read_bytes())
        self.assertEqual(ledger["artifacts"][self.credit], digest((root / self.credit).read_bytes()))

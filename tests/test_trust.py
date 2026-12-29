"""Synthetic host trust controls. Never issue a real receipt."""
from pathlib import Path
import sys
import tempfile
import unittest

from commons_engine import Approval, DataError, Engine, VERSION, digest, encode
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from fixture import A, build


class IsolatedTrust(unittest.TestCase):
    def test_historical_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, doc = build(root)
            package = root / "package"
            for item in doc["evidence"].values():
                item["status"] = "supported"  # Hypothetical fixture, in this temporary directory only.
            (package / "knowledge.json").write_bytes(encode(doc))
            old = dict(status="approved", dataset=doc["dataset"], edition=doc["edition"],
                       document=digest(encode(doc)), engine=VERSION, evidence=digest(encode(doc["evidence"])),
                       policy="1"*64, report="2"*64, review="3"*64, until="2021-01-01T00:00:00Z")
            old["from"] = "2020-01-01T00:00:00Z"
            raw = encode(old)
            pin = digest(raw)
            then = "2020-02-01T00:00:00Z"
            withdrawn = encode(dict(old, status="withdrawn"))
            for content, expected, at in [
                (raw, pin, None), (raw, "0"*64, then), (raw, pin, old["until"]),
                (withdrawn, pin, then), (withdrawn, digest(withdrawn), then),
            ]:
                with self.assertRaises(DataError):
                    Approval(content, expected_sha256=expected, replay_at=at)
            historical = Approval(raw, expected_sha256=pin, replay_at=then)
            reader = Engine.open(package, approval=historical)
            self.assertEqual(reader.run("device", id=A, device="keyboard")["status"], "historical")
            self.assertIsNone(Engine.open(package).identity["approval"])
            (package / "knowledge.json").write_bytes(encode(dict(doc, edition="2.0.0")))
            with self.assertRaises(DataError):
                Engine.open(package, approval=historical)

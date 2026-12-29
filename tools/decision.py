"""Verify an external review record against this candidate. Never grant publication."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(root, raw, pin, archive):
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError("Review digest differs from independent channel")
    review = json.loads(raw)
    ledger = root / "qualification/candidate.json"
    state = json.loads(ledger.read_bytes())
    if (review["decision"] != "pass" or review["published"] is not False
            or review["role"] not in {"technical", "scientific"}
            or not review["execution"] or state["published"] is not False):
        raise ValueError("Missing or inactive candidate decision")
    if review["ledger"] != fingerprint(ledger) or review["archive"] != fingerprint(archive):
        raise ValueError("Unreviewed artifacts")
    if review["source"] != state["identity"]["source"] or review["policy"] != state["policy"]:
        raise ValueError("Incompatible decision scope")
    for path, expected in state["artifacts"].items():
        part = Path(path)
        if part.is_absolute() or part.drive or ".." in part.parts or fingerprint(root / part) != expected:
            raise ValueError("Changed artifact")
    expiry = datetime.fromisoformat(state["earliest_recheck"])
    if not datetime.fromisoformat(review["completed_at"]) <= datetime.now(timezone.utc) < expiry:
        raise ValueError("Review is not current")
    return review


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("kit", type=Path)
    parser.add_argument("scientific", type=Path)
    parser.add_argument("scientific_sha256")
    parser.add_argument("technical", type=Path)
    parser.add_argument("technical_sha256")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    a = check(root, args.scientific.read_bytes(), args.scientific_sha256, args.kit)
    b = check(root, args.technical.read_bytes(), args.technical_sha256, args.kit)
    if (a["role"], b["role"]) != ("scientific", "technical") or a["execution"] == b["execution"]:
        raise ValueError("Require distinct executions")
    print("Independent candidate records match. Verify current external trust before use. No publication grant.")

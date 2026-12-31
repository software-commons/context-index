"""Verify external review records against this candidate. Never grant publication."""
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
from unicodedata import category
from uuid import UUID
from zipfile import BadZipFile, ZipFile


LEDGER = "qualification/candidate.json"


# Keep the original release and exact affected revisions available for replay only.
# Repackaging the files cannot resolve an evidence question.
HELD_SELECTION = "b41609d78422024507f819bade5cce9953c0b73e102761e6d04dd9c2022c6642"
HELD_CLAIMS = {
    ("c-01ffccc39d7648aca4b105d143bccf7a", 1),
    ("c-173be7bfe4a64c528c59f5a0d3eeaf65", 1),
}


def check_selected_revisions(state):
    """A new selection must omit or replace both disputed protocol 75 revisions."""
    selection = state.get("selection")
    bindings = state.get("bindings")
    if (not isinstance(selection, str) or len(selection) != 64
            or any(c not in "0123456789abcdef" for c in selection)
            or not isinstance(bindings, dict) or not bindings):
        raise ValueError("Missing or invalid candidate selection")
    if selection == HELD_SELECTION:
        raise ValueError("Context 1.0.0 is on hold for protocol 75 review")
    for uid, binding in bindings.items():
        claim = binding.get("claim") if isinstance(binding, dict) else None
        if (not isinstance(claim, dict) or claim.get("kind") != "claim"
                or claim.get("id") != "c-" + uid
                or type(claim.get("revision")) is not int or claim["revision"] < 1):
            raise ValueError("Invalid candidate claim reference")
        if (claim["id"], claim["revision"]) in HELD_CLAIMS:
            raise ValueError("Unresolved protocol 75 review in candidate selection")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate review or ledger field")
    return result


def execution_key(value):
    """UUID spellings share one identity. Other execution IDs are case sensitive."""
    if (not isinstance(value, str) or not value or value != value.strip()
            or any(category(c) in {"Cc", "Cf", "Cs", "Zl", "Zp"} for c in value)):
        raise ValueError("Expected a nonblank execution ID without control characters")
    try:
        key = UUID(value.lower())
    except ValueError:
        if value.lower().startswith("urn:uuid:"):
            raise ValueError("Invalid execution UUID")
        return value
    if key.int == 0:
        raise ValueError("Missing execution UUID")
    return key


def instant(text):
    if not isinstance(text, str):
        raise ValueError("Expected a review timestamp")
    value = datetime.fromisoformat(text)
    if value.tzinfo is None:
        raise ValueError("Review timestamp needs a time zone")
    return value


def check_files(root, kit, ledger, artifacts):
    """Compare the reviewed bytes without extracting or executing the archive."""
    members = {entry.filename: entry for entry in kit.infolist()}
    if len(members) != len(kit.infolist()):
        raise ValueError("Duplicate kit member")

    def compare(name, data):
        info = members.get(name)
        if info is None or info.file_size != len(data) or kit.read(info) != data:
            raise ValueError(f"Missing or different kit member: {name}")

    compare(LEDGER, ledger)
    for name, expected in artifacts.items():
        path = Path(name)
        if path.is_absolute() or path.drive or ".." in path.parts or path.as_posix() != name:
            raise ValueError("Invalid artifact path")
        data = (root / path).read_bytes()
        if digest(data) != expected:
            raise ValueError(f"Changed artifact: {name}")
        compare(name, data)


def check(root, raw, pin, archive):
    if digest(raw) != pin:
        raise ValueError("Review digest differs from independent channel")
    review = json.loads(raw, object_pairs_hook=unique_fields)
    ledger = (root / LEDGER).read_bytes()
    state = json.loads(ledger, object_pairs_hook=unique_fields)
    check_selected_revisions(state)
    execution_key(review["execution"])
    if (review["decision"] != "pass" or review["published"] is not False
            or review["role"] not in ("technical", "scientific")
            or state["published"] is not False):
        raise ValueError("Missing or inactive candidate decision")
    package = archive.read_bytes()
    if review["ledger"] != digest(ledger) or review["archive"] != digest(package):
        raise ValueError("Unreviewed artifacts")
    if review["source"] != state["identity"]["source"] or review["policy"] != state["policy"]:
        raise ValueError("Incompatible decision scope")
    try:
        with ZipFile(io.BytesIO(package)) as kit:
            check_files(root, kit, ledger, state["artifacts"])
    except BadZipFile as exc:
        raise ValueError("Invalid review kit") from exc
    if not instant(review["completed_at"]) <= datetime.now(timezone.utc) < instant(state["earliest_recheck"]):
        raise ValueError("Review is not current")
    return review


def check_pair(scientific, technical):
    if (scientific["role"], technical["role"]) != ("scientific", "technical"):
        raise ValueError("Require scientific and technical reviews in order")
    if execution_key(scientific["execution"]) == execution_key(technical["execution"]):
        raise ValueError("Require distinct executions")
    if any(scientific[k] != technical[k] for k in ("ledger", "archive")):
        raise ValueError("Reviews name different artifacts")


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
    check_pair(a, b)
    print("Independent candidate records match. Verify current external trust before use. No publication grant.")

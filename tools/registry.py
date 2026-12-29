"""Read-only admission and coverage audit, using the pinned SCES implementation."""
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import sys

from commons_engine import encode
from jsonschema import Draft202012Validator
from product import ROOT, inventory, read, project, resolve
from validate import POLICY, BUNDLE


def audit(root, policy):
    from importlib.util import module_from_spec, spec_from_file_location
    import subprocess
    revision = subprocess.check_output(["git", "-C", str(policy), "rev-parse", "HEAD"], text=True).strip()
    if revision != POLICY:
        raise ValueError("Unexpected policy commit")
    spec = spec_from_file_location("pinned_sces", policy / "tools/sces/validate.py")
    sces = module_from_spec(spec)
    spec.loader.exec_module(sces)
    if sces.policy_bundle() != BUNDLE:
        raise ValueError("SCES policy digest changed")
    evidence = sces.Registry(root, BUNDLE, datetime.now(timezone.utc),
                             repository="software-commons/context-index")
    rows, keys = inventory(root)
    admitted = set()
    candidates = Draft202012Validator(read(root / "schemas/domain/candidate.json"))
    for path in sorted((root / "registry/candidates").glob("*.json")):
        candidate = read(path)
        candidates.validate(candidate)
        if path.stem != candidate["id"]:
            raise ValueError("Candidate identity changed")
        if candidate["disposition"] == "admitted":
            uid = candidate["identity"]
            if uid in admitted or rows[uid]["claim"] != candidate["origin"]:
                raise ValueError("Ambiguous admission")
            admitted.add(uid)
    if admitted != rows.keys():
        raise ValueError("Missing admission")
    for row in rows.values():
        evidence.check_eligibility(sces.key(row["claim"]), evidence.now)
        if evidence.dispositions[sces.key(row["claim"])] != resolve(root, row["decision"]):
            raise ValueError("Stale disposition")
    coverage = root / "registry/coverage"
    report = read(coverage / "current.json")
    Draft202012Validator(read(root / "schemas/domain/coverage.json")).validate(report)
    if (report["admitted"] != len(rows) or report["counts"] != Counter(r["kind"] for r in rows.values())
            or report["registeredRevisions"] != len(evidence.entries["claim"])
            or report["failedRevisions"] != sum(d["verification"] == "review-failed"
                                                 for d in evidence.dispositions.values())):
        raise ValueError("Coverage counts differ")
    leads = {}
    for path in (root / "registry/candidates/discovery").glob("*.json"):
        lead = read(path)
        number = lead["row"]
        ids = lead["identities"]
        if (path.stem != lead["id"] or number in leads or not set(ids) <= admitted
                or bool(ids) != (lead["disposition"] == "admitted")
                or (ids and sorted(rows[x]["kind"] for x in ids) != ["access", "cohort"])):
            raise ValueError("Invalid screening disposition")
        leads[number] = lead["disposition"]
    frame = report["frame"]["literature"]
    if set(leads) != set(range(frame["occurrences"])) or Counter(leads.values()) != frame["decisions"]:
        raise ValueError("Unreconciled literature frame")
    snapshot = coverage / "snapshots" / (report["snapshot"] + ".json")
    if snapshot.parent != coverage / "snapshots" or snapshot.read_bytes() != encode(report):
        raise ValueError("Missing or stale coverage snapshot")
    source = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    project(rows, keys, source, "1.0.0")
    print(f"{len(rows)} independently reviewed admissions. Release decision checked separately.")


if __name__ == "__main__":
    audit(ROOT, Path(sys.argv[1]).resolve())

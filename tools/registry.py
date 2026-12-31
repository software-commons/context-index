"""Read-only admission and coverage audit, using the pinned SCES implementation."""
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import sys

from commons_engine import encode
from jsonschema import Draft202012Validator
from product import ROOT, inventory, read, project, resolve
from validate import POLICY, BUNDLE


# Only the two reviewed revision 2 proposals. A later correction needs a
# separately reviewed mapping that preserves these historical transitions.
PROTOCOL_75 = {
    "01ffccc39d7648aca4b105d143bccf7a": (
        "cohort", "e35c835ee21c66938d84202107616c16e20950da479186721891b6eed3126b13"),
    "173be7bfe4a64c528c59f5a0d3eeaf65": (
        "access", "c6007230d8561b2867d7c12ad593886ae72188fe1749df0f60ac867f44c9f636"),
}
HISTORICAL_REPORT = {
    "path": "sces/releases/context-v1-0-0/qualification.json",
    "sha256": "8e51f5bc233b37b4b4b9d700e160d276ed900c380f50b52f23fb9ce5db75615c",
}


def check_protocol_75(evidence, rows):
    """Check the two correction paths after SCES disposition and admission checks."""
    original = {uid: dict(kind="claim", id="c-" + uid, revision=1) for uid in PROTOCOL_75}
    replacements = {uid: dict(ref, revision=2) for uid, ref in original.items()}
    claim_ids = {ref["id"] for ref in original.values()}
    names = {"protocol-75-" + predicate for predicate, _ in PROTOCOL_75.values()}
    admitted = {uid: row["claim"] for uid, row in rows.items()
                if uid in PROTOCOL_75 or row["claim"]["id"] in claim_ids or row["data"]["key"] in names}
    replacing = any(ref != original.get(uid) for uid, ref in admitted.items())
    if replacing and admitted != replacements:
        raise ValueError("Incomplete or unexpected protocol 75 replacement")

    # SCES allows one immutable notice per release. Even before a replacement,
    # withdrawal of this known-affected report must cover both originals.
    # SCES validates every additional reference against the same report.
    withdrawn = evidence.check_advisories(evidence.check_releases())
    if "context-v1-0-0" in withdrawn:
        notice = evidence.json_file("sces/advisories/context-v1-0-0.json", "withdrawal")
        if (notice["report"] != HISTORICAL_REPORT
                or any(ref not in notice["affected"] for ref in original.values())):
            raise ValueError("Wrong protocol 75 advisory scope")
    elif replacing:
        raise ValueError("Missing protocol 75 advisory")

    # An omitted record may be invalidated or linked ahead of its partner.
    # Check every existing link, and require both to admit the replacements.
    for uid, (predicate, expected) in PROTOCOL_75.items():
        name = original[uid]["id"]
        if evidence.dispositions["claim", name, 2]["evidence"] == "superseded":
            raise ValueError(f"Review the next protocol 75 mapping for {predicate}")
        event = evidence.dispositions["claim", name, 1]
        if not replacing and event["evidence"] != "superseded":
            continue
        if event["evidence"] != "superseded" or event["successor"] != replacements[uid]:
            raise ValueError(f"Wrong protocol 75 successor for {predicate}")
        prior = evidence.resolve(event["replaces"], "disposition") if "replaces" in event else None
        if not prior or prior["target"] != original[uid] or prior["verification"] != "invalidated":
            raise ValueError(f"Missing protocol 75 invalidation for {predicate}")
        old = evidence.resolve(original[uid], "claim")
        new = evidence.resolve(replacements[uid], "claim")
        if (any(c["subject"] != "e-" + uid or c["predicate"] != predicate for c in (old, new))
                or old["scope"] != new["scope"]):
            raise ValueError(f"Changed protocol 75 identity or scope for {predicate}")
        if evidence.record_digest(("claim", name, 2)) != expected:
            raise ValueError(f"Changed protocol 75 revision 2 for {predicate}")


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
    check_protocol_75(evidence, rows)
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

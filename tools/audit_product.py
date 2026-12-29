"""Recompute the pre-approval artifact ledger. No approval or network access."""
import argparse
from pathlib import Path
import sys

from commons_engine import Engine, VERSION, digest, encode, parse
from product import ROOT, build, read, resolve
from crosswalk import check
from validate import ENGINE, POLICY, STANDARD, BUNDLE


def ledger(root):
    package = root / "knowledge"
    build(root, package, check=True)
    reader, attachments = Engine.open_product(package)
    doc = read(package / "knowledge.json")
    rich = parse(attachments["context.json"])
    selection = read(root / "sces/publication.json")
    report_dir = root / "sces/releases" / selection["release"]
    report = read(report_dir / "qualification.json")
    if report["policy_sha256"] != BUNDLE or reader.identity["approval"] is not None:
        raise ValueError("Policy or preapproval state changed")
    coverage = read(root / "registry/coverage/current.json")["frame"]
    if check(rich) != coverage["socLinks"] + coverage["naicsLinks"]:
        raise ValueError("Reconcile directional inventory")
    bindings = {}
    deadlines = set()
    for uid, row in rich.items():
        claim = resolve(root, row["claim"])
        deadlines.add(claim["revalidation"]["due"])
        record = resolve(root, row["decision"])
        verification = resolve(root, record["review"])
        sources = []
        for assessment in verification["assessments"]:
            edge = resolve(root, assessment["dependency"])
            source = resolve(root, edge["basis"])
            if source["kind"] != "source" or edge["claim"] != row["claim"]:
                raise ValueError("Unexpected evidence path")
            deadlines.add(source["revalidation"]["due"])
            sources.append(dict(ref=edge["basis"], dependency=assessment["dependency"],
                                record_sha256=digest(encode(source)), captured_sha256=source.get("captured_sha256"),
                                locator=edge["citation"]["locator"]))
        bindings[uid] = dict(claim=row["claim"], digest=row["sha256"], decision=row["decision"],
                             sources=sources, rich=digest(encode(row)))
    for row in doc["records"]:
        bindings[row["id"]]["projection"] = digest(encode(row))
    cases = read(package / "cases.json")
    operations = {}
    for case in cases:
        name = case["operation"]
        result = reader.run(name, **case["inputs"])
        expect = case["expect"]
        if (result["status"] != expect["status"] or result["status"] == "qualified" or
                digest(encode(result["value"])) != expect.get("sha256", digest(encode(expect.get("value"))))):
            raise ValueError(f"Reference result changed for {name}")
        record = operations.setdefault(name, dict(rule=result["operation_sha256"], receipts=[]))
        refs = sorted({key for part in result["trace"] for key in part["evidence"]})
        record["receipts"].append(dict(category=case["case"], inputs=result["input_sha256"],
                                       result=digest(encode(result)), evidence=refs))
    if set(operations) != set(reader.describe()["operations"]):
        raise ValueError("Missing operation receipts")
    paths = [root / name for name in ("sces/publication.json", "sces/adoption.json",
             "registry/coverage/current.json", "LICENSE", "NOTICE", "AGENTS.md", "README.md")]
    for folder in [package, report_dir, root / "registry/conditions", root / "schemas/domain", root / "docs", root / "LICENSES",
                   root / ".github/workflows", root / "tools", root / "tests", root / "research"]:
        paths.extend(p for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    return dict(status="candidate", published=False, identity=reader.identity,
                engine=VERSION, reader=ENGINE, baseline=POLICY, standard=STANDARD,
                policy=BUNDLE, selection=report["selection_sha256"], inputs=report["inputs_sha256"],
                earliest_recheck=min(deadlines), bindings=bindings, operations=operations,
                evidence=digest(encode(doc["evidence"])), artifacts={
                    p.relative_to(root).as_posix(): digest(p.read_bytes()) for p in paths})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    path = ROOT / "qualification/candidate.json"
    data = encode(ledger(ROOT))
    if args.write:
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(data)
    if path.read_bytes() != data:
        sys.exit("Candidate bindings differ")
    print(digest(data))

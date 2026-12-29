"""Compile the frozen registry into inspectable data and a Commons Engine product."""
import argparse
from collections import defaultdict
from pathlib import Path
import re

from commons_engine import Engine, VERSION, digest, encode, parse
from jsonschema import Draft202012Validator
from context import field, arg, expr

ROOT = Path(__file__).resolve().parents[1]
DATASET = "context-index"
PROFILE = "1.0.0"
RULES = "1.0.0"
TYPES = dict.fromkeys("kind scheme edition code basis frame device setting geography assistive".split(), "string")
TYPES.update(dict.fromkeys("minimum maximum days speed effective".split(), "integer"))
TYPES.update({"undecided": "boolean", "open": "boolean", "aggregate": "boolean", "active": "boolean"})


def read(path):
    if path.is_symlink():
        raise ValueError(f"Unexpected link {path}")
    return parse(path.read_bytes())


def resolve(root, ref):
    kind, name, rev = (ref[k] for k in ("kind", "id", "revision"))
    if kind not in {"claim", "dependency", "source", "verification", "disposition"} or not (
            re.fullmatch("[a-z][a-z0-9-]*", name) and type(rev) is int and rev > 0):
        raise ValueError("Invalid revision")
    path = root / "sces/records" / kind / f"{name}--{rev}.json"
    row = read(path)
    if any(row[k] != ref[k] for k in ("kind", "id", "revision")):
        raise ValueError(f"Wrong reference {name}")
    return row


def inventory(root, selection=None):
    schema = read(root / "schemas/domain/identity.json")
    validator = Draft202012Validator(schema)
    rows = {}
    keys = {}
    registry = root / "registry/entities"
    for path in sorted(registry.rglob("*.json")):
        item = read(path)
        validator.validate(item)
        uid = item["id"]
        if uid in rows or path != registry / uid[:2] / f"{uid}.json":
            raise ValueError("Duplicate ID or invalid shard")
        claim = resolve(root, item["claim"])
        if digest(encode(claim)) != item["sha256"] or claim["subject"] != "e-" + uid:
            raise ValueError(f"Stale claim {uid}")
        data = parse(claim["value"].encode())
        if data["key"] in keys or data["label"] != item["label"] or data["kind"] != item["kind"]:
            raise ValueError("Repeated key or mismatched presentation")
        decision = resolve(root, item["decision"])
        if (decision["target"] != item["claim"] or decision["evidence"] != "supported" or
                decision["verification"] != "independently-reviewed"):
            raise ValueError(f"Inactive claim {uid}")
        for phase in ("research", "review"):
            review = resolve(root, decision[phase])
            if (review["claim"] != item["claim"] or review["claim_sha256"] != item["sha256"]
                    or review["conclusion"] != "supported"):
                raise ValueError(f"Unverified {phase} for {uid}")
        keys[data["key"]] = uid
        rows[uid] = dict(item, data=data, scope=claim["scope"], limitations=claim["limitations"],
                         conditions=claim["conditions"])
    if not rows:
        raise ValueError("Empty registry")
    if selection is not None:
        expected = sorted(encode(r) for r in selection["claims"])
        if sorted(encode(row["claim"]) for row in rows.values()) != expected:
            raise ValueError("Unselected or missing claim")
    return rows, keys


def associations(rows, keys):
    edges = defaultdict(list)

    def connect(a, b, relation, inverse):
        for owner, target, kind in [(a, b, relation), (b, a, inverse)]:
            edges[owner].append(dict(id=target, relation=kind, evidence=[a, b]))

    for uid, row in rows.items():
        data = row["data"]
        for target in data.get("successors", []):
            connect(uid, keys[target], "successor", "predecessor")
        if "occupation" in data:
            connect(uid, keys[data["occupation"]], "classified-under", "profile")
        if data["key"].startswith("protocol-") and data["kind"] == "cohort":
            connect(uid, keys[data["key"].removesuffix("cohort") + "access"], "protocol", "population")
        if data["key"] in ("study-0", "study-2"):
            connect(uid, keys[{"study-0": "study-1", "study-2": "study-3"}[data["key"]]],
                    "protocol", "population")
    return edges


def rules(keys):
    ops = {}

    def add(name, kind, explanation, evidence=None, **spec):
        ops[name] = dict(kind=kind, explanation=explanation, evidence=evidence or ["policy"], **spec)

    add("lookup", "get", "Resolve a permanent ID or unique alias. Null facts remain unresolved.")
    add("search", "search", "Return every substring candidate. A code alone can span editions.")
    add("successors", "traverse", "Forward links in the slice. A split cannot assign an individual.",
        relation="successor")
    add("predecessors", "traverse", "Incoming links in the slice. No reverse equivalence.",
        relation="predecessor")
    add("hierarchy", "dependencies", "Return the SOC parent of an O*NET extension.",
        relation="classified-under")
    add("profiles", "traverse", "Enumerate O*NET extensions of a SOC occupation.", relation="profile")
    add("protocol", "traverse", "Retrieve the apparatus and setting for a study population.",
        relation="protocol")

    def rule(name, why, inputs, expression, evidence=None, output="boolean"):
        add(name, "rule", why, evidence, inputs=inputs, expression=expression, output=output)

    def const(value):
        return {"const": value}

    def choose(test, label, otherwise):
        return expr("if", test, const(label), otherwise)

    def equal(k):
        return expr("eq", field(k), arg(k))

    comparable = expr("all", equal("basis"), equal("edition"))
    inside = expr("all", expr("lte", field("minimum"), arg("count")),
                  expr("if", field("open"), const(True), expr("lt", arg("count"), field("maximum"))))
    invalid = expr("lt", arg("count"), const(0))
    size_args = dict(count="integer", basis="string", edition="string")
    rule("size", "Test enterprise employment at the stated edition. Upper endpoints are exclusive.",
         size_args, choose(invalid, "invalid", choose(expr("not", comparable), "incompatible",
                   choose(inside, "inside", const("outside")))), output="string")
    # Unsupported comparisons deliberately read a missing bound. They must not
    # silently enter either confirmed set.
    in_scope = expr("all", expr("eq", field("kind"), const("size")), comparable,
                    expr("not", invalid), field("active"))
    add("bands", "filter", "Keep incompatible units, periods and invalid inputs unresolved.",
        inputs=size_args, expression=expr("if", in_scope, inside, field("undecided")))
    disjoint = expr("any", expr("lte", arg("upper"), field("minimum")),
                    expr("if", field("open"), const(False), expr("lte", field("maximum"), arg("lower"))))
    contains = expr("all", expr("lte", field("minimum"), arg("lower")),
                    expr("if", field("open"), const(True), expr("lte", arg("upper"), field("maximum"))))
    within = expr("if", field("open"), const(False), expr("all", expr("lte", arg("lower"), field("minimum")),
                  expr("lte", field("maximum"), arg("upper"))))
    bad = expr("any", expr("lt", arg("lower"), const(0)), expr("lte", arg("upper"), arg("lower")))
    relation = choose(expr("all", contains, within), "equal",
                      choose(contains, "contains", choose(within, "within", const("partial"))))
    rule("overlap", "Compare enterprise cohorts on [lower, upper) in one frame. Never sum overlaps.",
         dict(frame="string", lower="integer", upper="integer"),
         choose(bad, "invalid", choose(expr("not", equal("frame")), "unknown",
                choose(disjoint, "disjoint", relation))), output="string")
    keyboard = [keys["study-0"], keys["study-1"]]
    vocabulary = {
        "device": ("modified-GTU-0077", "SKR-4200U", "GTU-0077", "standard"),
        "setting": ("laboratory", "field"),
        "geography": ("US-CA", "US-NY"),
        "assistive": ("eye-gaze-AAC", "switch"),
    }
    for name, explanation in [
        ("device", "Match the modified split test keyboard, distinct from the practice model."),
        ("setting", "Limit consideration to the recorded study setting."),
        ("geography", "Compare the documented geographic scope. Do not infer it from an employer."),
        ("assistive", "Compare the explicit access condition. Absence cannot establish ability.")
    ]:
        known = expr("any", *(expr("eq", arg(name), const(x)) for x in vocabulary[name]))
        rule(name, explanation, {name: "string"},
             expr("if", known, equal(name), field("undecided")))
    for name, why in [("days", "At least three days of split-keyboard experience."),
                      ("speed", "At least 40 net WPM in the specified ten-minute practice screen.")]:
        rule(name, why, {name: "integer"}, expr("if", expr("lt", arg(name), const(0)),
             field("undecided"), expr("lte", field(name), arg(name))), keyboard)
    rule("exclusions", "Self-reported current injury in the listed areas or difficulty typing all day excludes.",
         dict(injury="boolean", difficulty="boolean"),
         expr("if", expr("eq", field("code"), const("study-0")),
              expr("not", expr("any", arg("injury"), arg("difficulty"))), field("undecided")), keyboard)
    rule("effective", "Check the delayed effective date of the revised text, distinct from compliance. "
         "This lower bound gives no current legal determination.",
         dict(day="integer"), expr("lte", field("effective"), arg("day")), [keys["ci01-delay"]])
    return ops


def project(rows, keys, snapshot, edition):
    ledger = {"policy": dict(status="policy", revision=RULES, locator="context/interpretation")}
    edges = associations(rows, keys)
    output = []
    aliases_seen = set()
    for uid, row in sorted(rows.items()):
        claim = row["claim"]
        ledger[uid] = dict(status="supported", revision=str(claim["revision"]),
                           locator="sces:claim/" + claim["id"])
        d = row["data"]
        key = d["key"]
        values = {k: d.get(k) for k in ("kind", "scheme", "minimum", "maximum", "basis", "aggregate")}
        values.update(code=d.get("code", key), edition=d.get("edition", row["scope"]["edition"]),
                      active=row["status"] == "active")
        if d["kind"] == "size":
            values.update(open=d["maximum"] is None, frame="SUSB-2017-enterprise-employment")
        if key == "study-0":
            values.update(device="modified-GTU-0077", setting="laboratory", days=3, speed=40)
        if key == "study-2":
            values.update(assistive="eye-gaze-AAC")
        if key in ("ci01-state-ca", "ci01-state-ny"):
            values.update(geography=row["scope"]["territory"])
        if key == "ci01-delay":
            values.update(effective=20170321)
        facts = {k: dict(value=values.get(k), evidence=[uid]) for k in TYPES}
        if key == "study-0":
            for k in ("device", "setting"):
                facts[k]["evidence"].append(keys["study-1"])
        aliases = {key, *row["aliases"]}
        if "code" in d:
            scoped = "/".join(d[k] for k in ("owner", "scheme", "edition", "code"))
            if scoped.casefold() in aliases_seen:
                raise ValueError("Duplicate scoped code")
            aliases_seen.add(scoped.casefold())
            aliases.update([d["code"], scoped])
        output.append(dict(id=uid, label=row["label"], aliases=sorted(aliases), facts=facts,
                           links=sorted(edges[uid], key=lambda x: (x["relation"], x["id"])), evidence=[uid]))
    ops = rules(keys)
    rich = encode(rows)
    doc = dict(contract="software-commons/1.0", dataset=DATASET, edition=edition, source=snapshot,
               attachments={"context.json": digest(rich)}, requires=sorted({v["kind"] for v in ops.values()}),
               schema=dict(id="context-index/conditions", edition=PROFILE, fields=TYPES),
               rules=dict(edition=RULES, operations=ops), records=output, evidence=ledger,
               coverage=dict(scope="US occupational and publishing slices and documented study populations",
                             limitations=["Eligibility for consideration only", "Use context.json for original conditions, sampling, exclusions, uncertainty and directional cardinalities."],
                             exclusions={"rank": "No preferences or merits established",
                                         "compose": "Prose and scenario UI belong to clients",
                                         "sum": "No proof of distinct membership or population counts"}))
    Engine(doc)
    return doc, rich


def build(root, destination, *, check=False):
    if VERSION != "1.1.1":
        raise ValueError("Use the pinned Commons Engine reader")
    selection = read(root / "sces/publication.json")
    if not re.fullmatch("[a-z][a-z0-9-]*", selection["release"]):
        raise ValueError("Invalid release identity")
    report_dir = root / "sces/releases" / selection["release"]
    report = read(report_dir / "qualification.json")
    if (report["selection_sha256"] != digest((root / "sces/publication.json").read_bytes())
            or report["source_commit"] != selection["source_commit"]
            or report["synthetic"] is not False
            or report["claims"] != sorted(selection["claims"], key=lambda x: x["id"])
            or report["artifacts"] != [{"path": f"sces/releases/{selection['release']}/claims.json",
                                         "sha256": digest((report_dir / "claims.json").read_bytes())}]):
        raise ValueError("Invalid evidence report binding")
    if selection["dataset"] != DATASET or selection["schema_version"] != PROFILE:
        raise ValueError("Wrong dataset or profile")
    rows, keys = inventory(root, selection)
    doc, rich = project(rows, keys, selection["source_commit"], selection["dataset_version"])
    Draft202012Validator(read(root / "schemas/domain/context.json")).validate(parse(rich))
    from oracles import cases
    outputs = {"context.json": rich, "knowledge.json": encode(doc), "cases.json": encode(cases(doc, keys))}
    for name, content in outputs.items():
        path = destination / name
        if check:
            if path.is_symlink() or path.read_bytes() != content:
                raise ValueError(f"Stale output {name}")
        else:
            destination.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    if set(destination.iterdir()) != {destination / k for k in outputs}:
        raise ValueError("Unexpected product file")
    Engine.open_product(destination)
    return {k: digest(v) for k, v in outputs.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    print(build(ROOT, args.destination, check=args.check))

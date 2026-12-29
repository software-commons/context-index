"""Build a Context projection. Interpretation belongs to Commons Engine."""
from pathlib import Path
from commons_engine.algorithms import dependency_order
from commons_engine import Engine, digest, encode, parse

FIELDS = dict.fromkeys("owner scheme edition code device experience setting geography assistive "
                       "basis frame".split(), "string")
FIELDS.update(dict.fromkeys("start end minimum maximum low high".split(), "integer"))
FIELDS["active"] = "boolean"
DIMS = ("device", "experience", "setting", "geography", "assistive")
RELATIONS = "exact broader narrower partial split merged disputed unmapped".split()


def field(key):
    return {"field": key}


def arg(key):
    return {"input": key}


def expr(name, *args):
    return {name: list(args)}


def operations(basis):
    ops = {}

    def add(name, kind, reason, **spec):
        ops[name] = dict(kind=kind, explanation=reason, evidence=basis, **spec)

    def rule(name, reason, inputs, expression, output="boolean"):
        add(name, "rule", reason, inputs=inputs, expression=expression, output=output)

    add("lookup", "get", "Resolve one ID or unique alias, including historical identities.")
    add("search", "search", "Return alternatives across editions. Search cannot assign a code.")
    add("ancestors", "dependencies", "List broader parent nodes, root first.", relation="parent")
    add("successors", "traverse", "Forward candidates only. Check the source mapping type before reuse.",
        relation="successor")
    conditions = []
    for key in DIMS:
        check = expr("eq", field(key), arg(key))
        conditions.append(check)
        rule(key, f"Compare the required {key} to the supplied value.", {key: "string"}, check)
    window = expr("all", expr("lte", field("start"), arg("day")), expr("lt", arg("day"), field("end")))
    rule("window", "Test the inclusive start and exclusive end in UTC days since 1970.",
         {"day": "integer"}, window)
    add("eligible", "filter", "A match permits consideration only. Missing facts confer no eligibility.",
        inputs=dict(dict.fromkeys(DIMS, "string"), day="integer"),
        expression=expr("all", field("active"), window, *conditions))
    limits = expr("all", expr("lte", field("minimum"), arg("count")),
                  expr("lt", arg("count"), field("maximum")))
    def choose(test, yes, no):
        return expr("if", test, {"const": yes}, no)

    rule("size", "Compare like unit, period and basis only. The upper limit is exclusive.",
         {"count": "integer", "basis": "string"},
         choose(expr("lt", arg("count"), {"const": 0}), "invalid",
                choose(expr("not", expr("eq", field("basis"), arg("basis"))), "incompatible",
                       choose(limits, "inside", {"const": "outside"}))), "string")
    # Only half-open intervals in a single fully enumerated frame are comparable.
    disjoint = expr("any", expr("lte", field("high"), arg("low")),
                    expr("lte", arg("high"), field("low")))
    contains = expr("all", expr("lte", field("low"), arg("low")), expr("lte", arg("high"), field("high")))
    within = expr("all", expr("lte", arg("low"), field("low")), expr("lte", field("high"), arg("high")))
    rule("overlap", "Compare membership intervals in one frame. Only disjoint groups permit addition.",
         {"frame": "string", "low": "integer", "high": "integer"},
         choose(expr("lte", arg("high"), arg("low")), "invalid",
                choose(expr("not", expr("eq", field("frame"), arg("frame"))), "unknown",
                       choose(disjoint, "disjoint", choose(expr("all", contains, within), "equal",
                              choose(contains, "contains", choose(within, "within", {"const": "partial"})))))),
         "string")
    return ops


def load_registry(root, schema, selected):
    """Validate each entity against externally selected, hash-bound revisions."""
    from jsonschema import Draft202012Validator
    validator = Draft202012Validator(parse(Path(schema).read_bytes()))
    rows = {}
    for path in sorted(Path(root).rglob("*.json")):
        row = parse(path.read_bytes())
        validator.validate(row)
        key = row["id"]
        if key in rows or path != Path(root) / key[:2] / (key + ".json"):
            raise ValueError("duplicate or misplaced identity")
        if selected.get(row["claim"]) != digest(encode(row)):
            raise ValueError("unselected or changed binding")
        rows[key] = row
    if not rows or {row["claim"] for row in rows.values()} != set(selected):
        raise ValueError("empty registry or missing selected binding")
    return rows


def project(rows, evidence, rule_refs, edition):
    dependency_order({k: r['successors'] for k, r in rows.items()})
    records = []
    scoped_codes = set()
    for key, row in sorted(rows.items()):
        if row["id"] != key or row["mapping"] not in RELATIONS:
            raise ValueError("inconsistent identity or mapping")
        refs = [row["claim"]]
        facts = {k: dict(value=row["values"].get(k), evidence=refs) for k in FIELDS}
        for name in ("mapping", "kind"):
            facts[name] = dict(value=row[name], evidence=refs)
        for lower, upper in [("minimum", "maximum"), ("low", "high"), ("start", "end")]:
            a, b = (facts[k]["value"] for k in (lower, upper))
            if (a is None) != (b is None) or (a is not None and a >= b):
                raise ValueError("invalid interval")
        targets = row["successors"]
        if row["mapping"] == "split" and len(targets) < 2:
            raise ValueError("incomplete split")
        if (row["mapping"] == "unmapped") != (not targets):
            raise ValueError("missing mapping or unexpected target")
        if row["mapping"] == "exact" and len(targets) != 1:
            raise ValueError("exact mapping requires one target")
        links = [dict(relation="successor", id=t, evidence=refs) for t in sorted(targets)]
        if row.get("parent"):
            links.append(dict(relation="parent", id=row["parent"], evidence=refs))
        values = row["values"]
        parts = [values[k] for k in ("owner", "scheme", "edition", "code")]
        if any("/" in part or not part.strip() for part in parts):
            raise ValueError("invalid scoped code component")
        alias = "/".join(parts)
        if alias.casefold() in scoped_codes:
            raise ValueError("duplicate scoped code")
        scoped_codes.add(alias.casefold())
        if row.get("parent"):
            parent = rows.get(row["parent"])
            if not parent or any(parent["values"][k] != values[k] for k in ("owner", "scheme", "edition")):
                raise ValueError("parent outside classification edition")
        aliases = sorted(set(row["aliases"] + [alias, values["code"]]))
        records.append(dict(id=key, label=row["label"], aliases=aliases, facts=facts,
                            links=links, evidence=refs))
    ops = operations(rule_refs)
    raw = encode(rows)
    doc = dict(contract="software-commons/1.0", dataset="context-synthetic", edition=edition,
               source=digest(raw), attachments={"registry.json": digest(raw)},
               requires=sorted({op["kind"] for op in ops.values()}),
               coverage=dict(scope="Synthetic context tests only",
                             limitations=["No scientific authority", "Intervals require a shared frame"],
                             exclusions={"rank": "No preference weights", "compose": "No presentation policy"}),
               schema=dict(id="context/fixture", edition="0.1.0", fields=dict(FIELDS, mapping="string", kind="string")),
               rules=dict(edition="0.1.0", operations=ops), evidence=evidence, records=records)
    Engine(doc)
    return doc, raw


def explain(engine, key, **scenario):
    """Dispatch supplied dimensions separately so omissions stay visible."""
    if scenario.keys() - set(DIMS) - {"day"}:
        raise ValueError("unknown scenario dimension")
    results = {}
    for dim in (*DIMS, "day"):
        if dim not in scenario or scenario[dim] is None:
            results[dim] = {"state": "unresolved", "reason": "missing scenario value"}
            continue
        item = engine.run("window" if dim == "day" else dim, id=key, **{dim: scenario[dim]})
        results[dim] = dict(state={True: "matched", False: "contradicted", None: "unresolved"}[item["value"]],
                            reason=item["explanation"], result=item)
    return results

"""Compile reviewed, claim-bound condition tables into the shared expression language."""
import calendar
import re
from pathlib import Path

from commons_engine import parse, encode, digest
from jsonschema import Draft202012Validator
from context import arg, field, expr

PLAN = Path(__file__).resolve().parents[1] / "registry/conditions"
EXTRA = dict.fromkeys("yes no metrics either both codes codeFields available withheld".split(), "strings")
EXTRA.update(plan="string", exclusions="boolean", owner="string", unknownText="string")
UNKNOWN = field("undecided")


def catalog(rows, keys, path=PLAN):
    schema = PLAN.parents[1] / "schemas/domain/conditions.json"
    validate = Draft202012Validator(parse(schema.read_bytes())).validate
    plans = {}
    for file in sorted(path.rglob("*.json")):
        uid = file.stem
        if file.is_symlink() or uid not in rows or file != path / uid[:2] / f"{uid}.json":
            raise ValueError("Invalid condition shard")
        key = rows[uid]["data"]["key"]
        plans[key] = parse(file.read_bytes())
    return validate_plans(rows, keys, plans, validate)


def validate_plans(rows, keys, plans, validate):
    paired = set()
    for key, spec in plans.items():
        validate(spec)
        row = rows[keys[key]]
        if ("pair" in spec) != (row["kind"] == "cohort"):
            raise ValueError("Pair required exclusively for a cohort")
        for field_name, term in spec.get("legacy", {}).items():
            if field_name in ("days", "speed", "effective"):
                expected = {"days": "days", "speed": "wpm", "effective": "YYYYMMDD"}[field_name]
                m = spec["measures"][term]
                if m["unit"] != expected or m["high"] is not None or m["uncertain"]:
                    raise ValueError("Incompatible compatibility rule")
            if field_name == "exclusions":
                logic, a, b = spec["groups"]["exclusions"]
                if logic != "all" or a not in spec["no"] or b not in spec["no"]:
                    raise ValueError("Expected two negative predicates")

        if spec["claim_sha256"] != row["sha256"] or not spec["manual"].strip():
            raise ValueError("Stale condition review or missing limitations")
        names = spec["yes"] + spec["no"] + list(spec["measures"]) + list(spec["groups"])
        if (not names or len(set(names)) != len(names)
                or any(not re.fullmatch("[a-zA-Z0-9.-]+", n) for n in names)
                or not set(spec.get("observed", [])) <= set(names)):
            raise ValueError("Ambiguous condition")
        if not set(spec.get("consistent", [])) <= set(names):
            raise ValueError("Unknown consistency target")
        for name, m in spec["measures"].items():
            if (set(m) != {"unit", "low", "high", "uncertain"} or not m["unit"]
                    or type(m["low"]) is not int or m["low"] < 0
                    or m["high"] is not None and (type(m["high"]) is not int or m["high"] < m["low"])
                    or any(type(x) is not int for x in m["uncertain"])):
                raise ValueError("Invalid range")

        def visit(name, path):
            if name in path or name not in names:
                raise ValueError("Missing or cyclic condition")
            if name in spec["groups"]:
                logic, a, b = spec["groups"][name]
                if logic not in ("all", "any") or a == b:
                    raise ValueError("Invalid group")
                visit(a, path | {name})
                visit(b, path | {name})
        for name in spec["groups"]:
            visit(name, set())
        if row["kind"] == "cohort":
            pair = spec["pair"]
            other = rows[keys[pair]]
            if (pair in paired or pair not in plans or other["kind"] != "access"
                    or other["data"]["source"] != row["data"]["source"]):
                raise ValueError("Unexpected study pairing")
            paired.add(pair)
    for key, uid in keys.items():
        row = rows[uid]
        if row["kind"] not in {"industry", "occupation", "profile", "size"} and key not in plans:
            raise ValueError("Unclassified record")
        if row["kind"] == "access" and "source" in row["data"] and key not in paired:
            raise ValueError("Unpaired protocol")
    return plans


def token(name, measure):
    return digest(encode([name, measure]))


def project_plan(data, plans, values):
    spec = plans.get(data["key"])
    values.update(owner=data.get("owner"), yes=[], no=[], metrics=[], either=[], both=[],
                  codes=[], codeFields=[], available=[], withheld=[], exclusions=False)
    if spec:
        values.update(plan=encode(spec).decode().strip(), yes=spec["yes"], no=spec["no"],
                      metrics=[token(n, m) for n, m in spec["measures"].items()])
        values["codeFields"] = sorted(spec.get("codes", {}))
        values["codes"] = [k + "/" + v for k, v in spec.get("codes", {}).items()]
        for name, (op, _, _) in spec["groups"].items():
            values["both" if op == "all" else "either"].append(name)
        for key, value in spec.get("legacy", {}).items():
            values[key] = spec["measures"][value]["low"] if key in ("effective", "speed", "days") else value
    if data["kind"] == "profile":
        for item in data["skills"]:
            name = item["Scale ID"] + "/" + item["Element ID"]
            blocked = item["Not Relevant"] == "Y" or item["Recommend Suppress"] == "Y"
            values["withheld" if blocked else "available"].append(name)
        values["available"].extend("task/" + t["Task ID"] for t in data["tasks"])


def const(value):
    return {"const": value}


def select(test, yes, no=UNKNOWN):
    return expr("if", test, yes, no)


def equal(a, b):
    return expr("eq", a, const(b))


def valid_date(day):
    # The common language has no modulo or date operator. Compile exact Gregorian ranges.
    windows = []
    for year in range(2000, 2031):
        for month in range(1, 13):
            base = year * 10000 + month * 100
            windows.append(expr("all", expr("lte", const(base + 1), day),
                                expr("lte", day, const(base + calendar.monthrange(year, month)[1]))))
    return expr("any", expr("any", *windows[:200]), expr("any", *windows[200:]))


def expand(rule, plans, rows):
    def has(field_name, key):
        return expr("contains", field(field_name), key)

    name = arg("term")
    rule("attribute", "Compare one documented property. A descriptive mismatch is not an exclusion.",
         dict(term="string", present="boolean"),
         select(has("yes", name), arg("present"), select(has("no", name), expr("not", arg("present")))))
    rule("profile-item", "Check task or analyst-rating availability for description. False means flagged.",
         dict(item="string"), select(has("available", arg("item")), const(True),
                                    select(has("withheld", arg("item")), const(False))))
    # Input vocabulary is a closed policy whitelist, never a claim about an unselected code.
    vocabulary = sorted("/".join(r["data"][k] for k in ("owner", "scheme", "edition", "code"))
                        for r in rows.values() if "code" in r["data"])
    supplied = expr("concat", arg("owner"), const("/"), arg("scheme"), const("/"),
                    arg("edition"), const("/"), arg("code"))
    rule("code", "Compare the publisher code only within the same owner, scheme and edition.",
         dict(owner="string", scheme="string", edition="string", code="string"),
         select(expr("all", *[expr("eq", arg(k), field(k)) for k in ("owner", "scheme", "edition")],
                     expr("contains", const(vocabulary), supplied)), expr("eq", arg("code"), field("code"))))
    code = expr("concat", arg("field"), const("/"), arg("value"))
    known = sorted({k + "/" + v for spec in plans.values() for k, v in spec.get("codes", {}).items()})
    recognized = expr("contains", const(known), code)
    rule("field-code", "Compare an exact published field and string within the record edition.",
         dict(field="string", value="string", edition="string"),
         select(expr("all", recognized, expr("eq", arg("edition"), field("edition")),
                     expr("contains", field("codeFields"), arg("field")),
                     expr("not", expr("contains", arg("field"), const("/"))),
                     expr("not", expr("contains", arg("value"), const("/")))),
                has("codes", code)))
    value = arg("amount")
    definitions = {token(n, m): (n, m) for spec in plans.values() for n, m in spec["measures"].items()}
    def any_of(expressions):
        if len(expressions) <= 256:
            return expr("any", *expressions)
        return any_of([expr("any", *expressions[i:i+256]) for i in range(0, len(expressions), 256)])

    matches, answers = [], []
    for fingerprint, (n, m) in sorted(definitions.items()):
        test = expr("all", equal(name, n), equal(arg("unit"), m["unit"]),
                    has("metrics", const(fingerprint)))
        for excluded in m["uncertain"]:
            test = expr("all", test, expr("not", equal(value, excluded)))
        bounds = [expr("lte", const(m["low"]), value)]
        if m["high"] is not None:
            bounds.append(expr("lte", value, const(m["high"])))
        matches.append(test)
        answers.append(expr("all", test, *bounds))
    valid = select(equal(arg("unit"), "YYYYMMDD"), valid_date(value), expr("lte", const(0), value))
    for unit, ceiling in [("basis-points", 10000), ("hours-per-week", 168), ("minutes-per-workday", 1440)]:
        valid = expr("all", valid, expr("any", expr("not", equal(arg("unit"), unit)),
                                         expr("lte", value, const(ceiling))))
    valid = expr("all", valid, expr("any", expr("not", equal(arg("unit"), "hundredth-cm")),
                                     expr("lt", const(0), value)))
    rule("measure", "Compare an exact integer and unit against the selected record's documented bounds.",
         dict(term="string", unit="string", amount="integer"),
         select(expr("all", valid, any_of(matches)), any_of(answers)))

    def decode(key):
        return select(equal(arg(key), "matched"), const(True),
                      select(equal(arg(key), "contradicted"), const(False)))

    a, b = decode("left"), decode("right")
    known = expr("all", *(expr("contains", const(["matched", "contradicted", "unresolved"]), arg(k))
                          for k in ("left", "right")))
    rule("clause", "Combine the two named component results in declared order. A decisive input suffices.",
         dict(term="string", left="string", right="string"),
         select(known, select(has("both", name), expr("all", a, b),
                              select(has("either", name), expr("any", a, b)))))

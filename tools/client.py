"""Offline example and typed scenario dispatch. The pinned engine makes decisions."""
from datetime import date
import json
import sys

from commons_engine import Engine, parse


STATES = {True: "matched", False: "contradicted", None: "unresolved"}


def _validated(reader, identity):
    answer = reader.run("lookup", id=identity)
    row = answer["value"]
    if row is None:
        raise ValueError("Unavailable lookup")
    uid = row["id"]
    facts = row["facts"]
    live = facts["active"]["value"] is True and all(
        ref["status"] == "supported" for part in answer["trace"]
        for key, ref in part["evidence"].items() if key == uid)
    raw = facts["plan"]["value"]
    return row, (parse(raw.encode()) if live and raw else {}), answer["trace"], live


def _result(answer, reason, gaps=()):
    value = answer["value"]
    if value is not None and type(value) is not bool:
        raise ValueError("Select a boolean condition")
    if value is None:
        reason = "No supported decision for this record and input."
    return dict(condition=STATES[value], reason=reason, evidence=answer["trace"],
                status=answer["status"], input_sha256=answer["input_sha256"],
                operation_sha256=answer["operation_sha256"], missing=sorted(gaps))


def _missing(evidence, gaps, reason=None):
    return dict(condition="unresolved", status="unresolved", evidence=evidence, missing=sorted(gaps),
                reason=reason or "Missing " + ", ".join(sorted(gaps)))


def checklist(reader, identity, scenario):
    """Boolean terms take bool. Measurements take {amount: int, unit: str}. Missing means unknown."""
    row, plan, evidence, live = _validated(reader, identity)
    if not live or not plan:
        return dict(id=row["id"], state="unavailable", results={}, evidence=evidence)
    terms = set(plan["yes"] + plan["no"]) | set(plan["measures"])
    if not isinstance(scenario, dict) or scenario.keys() - terms:
        raise ValueError("Unrecognized or derived term for this record")
    results = {}
    observed = set(plan.get("observed", []))

    def evaluate(term):
        if term in results:
            return results[term]
        value = scenario.get(term)
        if term in plan["groups"]:
            logic, first, second = plan["groups"][term]
            a, b = evaluate(first), evaluate(second)
            if first in observed or second in observed:
                observed.add(term)
            answer = reader.run("clause", id=row["id"], term=term, left=a["condition"], right=b["condition"])
            result = _result(answer, f"{logic} of {first}, {second}", set(a["missing"] + b["missing"]))
            result["components"] = {first: a["condition"], second: b["condition"]}
            result["reason"] = f"{logic} of {first} ({a['condition']}) and {second} ({b['condition']})"
        elif value is None:
            result = _missing(evidence, [term])
        elif term in plan["measures"]:
            bounds = plan["measures"][term]
            if not isinstance(value, dict) or set(value) != {"unit", "amount"}:
                raise ValueError("Expected explicit amount and unit")
            answer = reader.run("measure", id=row["id"], term=term, **value)
            result = _result(answer, f"{term} in {bounds['unit']} with inclusive limits "
                             f"{bounds['low']} to {bounds['high'] if bounds['high'] is not None else 'open'}")
            if value["unit"] != bounds["unit"]:
                result["reason"] = "Incompatible unit. Expected " + bounds["unit"]
            elif value["amount"] in bounds["uncertain"]:
                result["reason"] = "Disputed threshold. See the recorded limitation."
        else:
            answer = reader.run("attribute", id=row["id"], term=term, present=value)
            result = _result(answer, term + (" present" if term in plan["yes"] else " absent"))
        result["role"] = "description" if term in observed else "condition"
        results[term] = result
        return result

    for term in sorted(terms | set(plan["groups"])):
        evaluate(term)
    known = {results[k]["condition"] for k in plan.get("consistent", [])} - {"unresolved"}
    if len(known) > 1:
        raise ValueError("Conflicting aggregate and component evidence")
    return dict(id=row["id"], state="dimensions-only", results=results, manual=plan["manual"],
                protocol=plan.get("pair"), evidence=evidence)


def conditions(reader, identity, scenario):
    """Legacy dimensions and direct boolean rules, including partial exclusion evidence."""
    row, plan, trace, live = _validated(reader, identity)
    key = row["id"]
    available = reader.describe()["operations"]
    results = {}
    requested = dict(scenario)
    if row["facts"]["kind"]["value"] == "cohort":
        for dimension in ("geography", "assistive", "device", "setting", "days", "speed", "exclusions"):
            requested.setdefault(dimension, {})
    for name, supplied in requested.items():
        operation = available.get(name, {})
        if operation.get("kind") != "rule" or operation["output"] != "boolean" or not isinstance(supplied, dict):
            raise ValueError(f"Expected boolean rule inputs for {name}")
        required = {k: v for k, v in operation["inputs"].items() if k != "id"}
        if supplied.keys() - required.keys():
            raise ValueError(f"Unexpected {name} input")
        for k, value in supplied.items():
            if value is not None and type(value) is not {"string": str, "integer": int, "boolean": bool}[required[k]]:
                raise ValueError(f"Invalid {name}.{k}")
        absent = sorted(k for k in required if supplied.get(k) is None)
        if not live:
            results[name] = _missing(trace, absent, "Inactive or unsupported record")
            continue
        if name == "exclusions" and absent and plan.get("legacy", {}).get(name):
            _, first, second = plan["groups"][name]
            screen = checklist(reader, key, {first: supplied.get("injury"), second: supplied.get("difficulty")})
            results[name] = screen["results"][name]
            results[name]["missing"] = absent
            continue
        if absent:
            results[name] = _missing(trace, absent)
            continue
        if name == "effective":
            day = str(supplied["day"])
            if len(day) != 8 or not day.isdecimal():
                raise ValueError("Expected YYYYMMDD")
            date(int(day[:4]), int(day[4:6]), int(day[6:]))
        answer = reader.run(name, id=key, **supplied)
        reason = answer["explanation"]
        if name in ("days", "speed", "effective") and name in plan.get("legacy", {}):
            term = plan["legacy"][name]
            bound = plan["measures"][term]
            reason = f"{term} requires at least {bound['low']} {bound['unit']}."
        elif name in ("setting", "device", "assistive", "geography"):
            reason = f"Compare {name} with {row['facts'][name]['value']}."
        results[name] = _result(answer, reason)
    return results


def demonstrate(path):
    reader, attachments = Engine.open_product(path)
    data = parse(attachments["context.json"])

    def row(query):
        result = reader.run("lookup", id=query)
        item = data[result["value"]["id"]]
        if item["status"] != "active" or any(
                ref["status"] not in ("policy", "supported")
                for part in result["trace"] for ref in part["evidence"].values()):
            raise ValueError("Withheld evidence")
        return item

    study, setting = row("study-0"), row("study-1")
    scenario = dict(device={"device": "modified-GTU-0077"}, days={"days": 3},
                    speed={"speed": 40}, setting={"setting": "laboratory"},
                    exclusions={"injury": False, "difficulty": False},
                    geography={}, assistive={})
    examples = {}
    for name, changes in [
        ("threshold", {}), ("novice", {"days": {"days": 0}}),
        ("different-device", {"device": {"device": "standard"}}),
        ("field", {"setting": {"setting": "field"}}),
        ("below-screen", {"speed": {"speed": 39}}),
        ("exclusion", {"exclusions": {"injury": False, "difficulty": True}}),
    ]:
        examples[name] = conditions(reader, study["id"], dict(scenario, **changes))
    replay = {"2010": {}, "2018": {}}
    for kind, code in [("developer", "15-1132"), ("actuary", "15-2011")]:
        item = row(f"BLS/SOC/2010/{code}")
        targets = reader.run("successors", id=item["id"])["value"]
        replay["2010"][kind] = dict(id=item["id"], label=item["label"],
                                     claim=item["claim"], population=study["id"], successors=targets)
        candidates = [row(link["link"]["id"]) for link in targets]
        replay["2018"][kind] = dict(original=item["id"], population=study["id"],
                                     candidates=[dict(id=x["id"], label=x["label"], claim=x["claim"],
                                                      same_code=x["data"]["code"] == code)
                                                 for x in candidates],
                                     ambiguous=len(candidates) != 1)
    return dict(identity=reader.identity,
                workflow=dict(role="study participant", population=study["id"],
                              protocol=setting["id"], sector_options=row("susb-frame")["data"]["sectors"]),
                workload=dict(universe=study["data"]["universe"], entry=study["data"]["statement"],
                              enterprise_band=row("Census/SUSB-annual/2017/04")["data"]),
                observation=dict(frame=study["data"]["frame"], limits=study["limitations"],
                                 geography="unresolved", claim=study["claim"]),
                atlas=examples, replay=replay,
                checklist=checklist(reader, study["id"], {"current-arm-injury": True}),
                limits="Independent requests. No evidence connects the study participants to any listed occupation or employer. A complete condition match only permits consideration.")


if __name__ == "__main__":
    print(json.dumps(demonstrate(sys.argv[1]), ensure_ascii=True, indent=2, sort_keys=True))

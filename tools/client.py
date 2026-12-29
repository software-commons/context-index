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
    support = {ref["status"] for part in answer["trace"]
               for key, ref in part["evidence"].items() if key == uid}
    live = facts["active"]["value"] is True and support == {"supported"}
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


def _definitions(plan):
    """Describe comparisons without interpreting caller input."""
    terms = {}
    observed = set(plan.get("observed", []))

    def define(term):
        if term in terms:
            return terms[term]
        if term in plan["groups"]:
            logic, left, right = plan["groups"][term]
            expected = dict(logic=logic, terms=[left, right])
            children = [define(k) for k in (left, right)]
            if any(c["role"] == "description" for c in children):
                observed.add(term)
        elif term in plan["measures"]:
            expected = plan["measures"][term]
        else:
            expected = term in plan["yes"]
        role = "description" if term in observed else "condition"
        terms[term] = dict(expected=expected, role=role)
        return terms[term]

    for term in sorted(set(plan["yes"] + plan["no"]) | plan["measures"].keys() | plan["groups"].keys()):
        define(term)
    return terms


def _explain(term, definition, value, result):
    expected = definition["expected"]
    label = "Described" if definition["role"] == "description" else "Expected for comparison"
    if isinstance(expected, bool):
        target = "present" if expected else "absent"
        actual = {True: "yes", False: "no", None: "unknown"}[value]
    else:
        upper = expected["high"]
        target = f"at least {expected['low']}" if upper is None else f"{expected['low']} through {upper} inclusive"
        target += " " + expected["unit"]
        actual = "unknown" if value is None else f"{value['amount']} {value['unit']}"
    reason = f"{label} {term} {target}. Supplied answer was {actual}."
    if value is None:
        reason += " Missing input."
    elif result["condition"] == "unresolved":
        if isinstance(expected, dict) and value["unit"] != expected["unit"]:
            reason += " Incompatible unit."
        elif isinstance(expected, dict) and value["amount"] in expected["uncertain"]:
            reason += " Disputed threshold."
        else:
            reason += " No supported comparison."
    result.update(definition, supplied=value, reason=reason)


def _manual(reader, row, evidence, plan):
    # Shared caveats can refer to either half of a study. Gate them on both.
    for link in row["links"]:
        if link["relation"] in ("protocol", "population"):
            _, _, partner, live = _validated(reader, link["id"])
            return (plan["manual"] if live else None), evidence + partner
    return plan["manual"], evidence


def checklist(reader, identity, scenario):
    """Boolean terms take bool. Measurements take {amount: int, unit: str}. Missing means unknown."""
    row, plan, evidence, live = _validated(reader, identity)
    if not live or not plan:
        return dict(id=row["id"], state="unavailable", results={}, evidence=evidence)
    definitions = _definitions(plan)
    terms = set(plan["yes"] + plan["no"]) | set(plan["measures"])
    if not isinstance(scenario, dict) or scenario.keys() - terms:
        raise ValueError("Unrecognized or derived term for this record")
    results = {}
    for term, definition in definitions.items():
        value = scenario.get(term)
        if term in plan["groups"]:
            logic, first, second = plan["groups"][term]
            a, b = results[first], results[second]
            answer = reader.run("clause", id=row["id"], term=term, left=a["condition"], right=b["condition"])
            components = {first: a["condition"], second: b["condition"]}
            result = _result(answer, answer["explanation"], set(a["missing"] + b["missing"]))
            result.update(definition, components=components, supplied=None)
            result["reason"] = (f"Compare {logic} of {first}, {second}. Derived from "
                                f"{first} ({a['condition']}) and {second} ({b['condition']}).")
        else:
            if value is None:
                result = _missing(evidence, [term])
            elif term in plan["measures"]:
                if (not isinstance(value, dict) or set(value) != {"unit", "amount"}
                        or type(value["amount"]) is not int or not isinstance(value["unit"], str)):
                    raise ValueError("Expected integer amount and explicit unit")
                value = dict(value)
                result = _result(reader.run("measure", id=row["id"], term=term, **value), "")
            else:
                if type(value) is not bool:
                    raise ValueError("Expected a boolean property")
                result = _result(reader.run("attribute", id=row["id"], term=term, present=value), "")
            _explain(term, definition, value, result)
        result["claim_sha256"] = plan["claim_sha256"]
        results[term] = result
    known = {results[k]["condition"] for k in plan.get("consistent", [])} - {"unresolved"}
    if len(known) > 1:
        raise ValueError("Conflicting aggregate and component evidence")
    manual, manual_evidence = _manual(reader, row, evidence, plan)
    return dict(id=row["id"], state="dimensions-only", results=results, manual=manual,
                manual_evidence=manual_evidence, protocol=plan.get("pair"), evidence=evidence)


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
        result = dict(expected=None, supplied=dict(supplied), role="unsupported")
        results[name] = result
        if not live:
            result.update(_missing(trace, absent, "Inactive or unsupported record"))
            continue
        if plan:
            result["claim_sha256"] = plan["claim_sha256"]
        legacy = plan.get("legacy", {})
        if name == "exclusions" and legacy.get(name):
            _, first, second = plan["groups"][name]
            screen = checklist(reader, key, {first: supplied.get("injury"), second: supplied.get("difficulty")})
            details = screen["results"]
            result.update(details[name], missing=absent, supplied=dict(supplied),
                          operands={"injury": details[first], "difficulty": details[second]})
            if not absent:
                # Retain the original operation receipt for complete requests.
                direct = _result(reader.run(name, id=key, **supplied), result["reason"])
                if direct["condition"] != result["condition"]:
                    raise ValueError("Inconsistent exclusion rule")
                result.update(direct)
            continue
        term = supplied.get("term")
        if name in ("speed", "days", "effective"):
            term = legacy.get(name)
        if name in ("speed", "days", "exclusions") and name not in legacy and plan:
            result["checklist"] = _definitions(plan)
        if name in ("attribute", "measure", "clause", "speed", "days", "effective") and plan:
            definition = _definitions(plan).get(term)
            if definition:
                target = definition["expected"]
                kind = ("attribute" if isinstance(target, bool) else
                        "clause" if "logic" in target else "measure")
                if name == kind or name in ("speed", "days", "effective"):
                    result.update(definition, term=term)
        elif name in ("setting", "device", "assistive", "geography"):
            fact = row["facts"][name]
            refs = {k: v["status"] for part in trace for k, v in part["evidence"].items()}
            if fact["value"] is not None and all(refs.get(k) == "supported" for k in fact["evidence"]):
                result.update(expected=fact["value"], role="description", sources=fact["evidence"])
        elif name == "code" and all(row["facts"][k]["value"] is not None for k in required):
            result.update(expected={k: row["facts"][k]["value"] for k in required}, role="description")
        elif name == "field-code" and supplied.get("field") in plan.get("codes", {}):
            result.update(expected=dict(field=supplied["field"], value=plan["codes"][supplied["field"]],
                                        edition=row["facts"]["edition"]["value"]), role="description")
        elif name == "profile-item" and row["facts"]["kind"]["value"] == "profile":
            for state in ("available", "withheld"):
                if supplied.get("item") in row["facts"][state]["value"]:
                    result.update(expected={"available": True}, role="description", disposition=state)
        if absent:
            result.update(_missing(trace, absent))
        else:
            if name == "effective":
                day = str(supplied["day"])
                if len(day) != 8 or not day.isdecimal():
                    raise ValueError("Expected YYYYMMDD")
                date(int(day[:4]), int(day[4:6]), int(day[6:]))
            answer = reader.run(name, id=key, **supplied)
            result.update(_result(answer, answer["explanation"]))
        if "disposition" in result:
            result["reason"] = (f"Availability check for supplied item {supplied['item']}. "
                                f"Recorded disposition is {result['disposition']}.")
        elif result["expected"] is not None:
            label = "Described" if result["role"] == "description" else "Expected for comparison"
            result["reason"] = (f"{label} {result.get('term', name)} {json.dumps(result['expected'], sort_keys=True)}. "
                                f"Supplied {json.dumps(supplied, sort_keys=True)}. " + result["reason"])
        elif "checklist" in result:
            result["reason"] += " Inspect checklist terms and units separately. No input was transferred."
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
    comparison = checklist(reader, "protocol-18-cohort", {
        "touch-typist": False, "past-upper-extremity-disorder": True,
        "touch-ability": {"amount": 45, "unit": "wpm"},
        "errors": {"amount": 500, "unit": "basis-points"}})
    discovery = conditions(reader, "protocol-18-cohort", {"speed": {"speed": 45}})
    return dict(identity=reader.identity, comparison=comparison, discovery=discovery["speed"],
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

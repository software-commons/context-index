"""Read-only offline example. Only the separately installed Commons Engine is needed."""
from datetime import date
import json
import sys

from commons_engine import Engine, parse


def conditions(reader, identity, scenario):
    """Dispatch each dimension independently. Missing inputs cannot imply a mismatch."""
    record = reader.run("lookup", id=identity)
    key = record["value"]["id"]
    available = reader.describe()["operations"]
    results = {}
    for name, supplied in scenario.items():
        if available[name]["kind"] != "rule":
            raise ValueError(f"Expected rule {name}")
        required = set(available[name]["inputs"]) - {"id"}
        if supplied.keys() - required:
            raise ValueError(f"Unexpected {name} input")
        absent = sorted(k for k in required if supplied.get(k) is None)
        if absent:
            results[name] = dict(condition="unresolved", reason="Missing " + ", ".join(absent),
                                 evidence=record["trace"])
            continue
        if name == "effective":
            day = str(supplied["day"])
            if len(day) != 8 or not day.isdecimal():
                raise ValueError("Expected YYYYMMDD")
            date(int(day[:4]), int(day[4:6]), int(day[6:]))
        answer = reader.run(name, id=key, **supplied)
        value = answer["value"]
        if value is not None and type(value) is not bool:
            raise ValueError("Select a boolean condition")
        reason = answer["explanation"]
        if value is None:
            reason += " The evidence does not resolve this condition."
        results[name] = dict(condition={True: "matched", False: "contradicted", None: "unresolved"}[value],
                             reason=reason, evidence=answer["trace"], status=answer["status"],
                             input_sha256=answer["input_sha256"])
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
    replay = {}
    for edition, code, stable in [("2010", "15-1132", "15-2011"), ("2018", "15-1252", "15-2011")]:
        replay[edition] = {}
        for kind, target in [("developer", code), ("actuary", stable)]:
            item = row(f"BLS/SOC/{edition}/{target}")
            replay[edition][kind] = dict(id=item["id"], label=item["label"],
                                         claim=item["claim"], population=study["id"],
                                         successors=reader.run("successors", id=item["id"])["value"])
    return dict(identity=reader.identity,
                workflow=dict(role="study participant", population=study["id"],
                              protocol=setting["id"], sector_options=row("susb-frame")["data"]["sectors"]),
                workload=dict(universe=study["data"]["universe"], entry=study["data"]["statement"],
                              enterprise_band=row("Census/SUSB-annual/2017/04")["data"]),
                observation=dict(frame=study["data"]["frame"], limits=study["limitations"],
                                 geography="unresolved", claim=study["claim"]),
                atlas=examples, replay=replay,
                limits="Independent requests. No evidence connects the study participants to any listed occupation or employer. A complete condition match only permits consideration.")


if __name__ == "__main__":
    print(json.dumps(demonstrate(sys.argv[1]), ensure_ascii=True, indent=2, sort_keys=True))

"""Offline example. Requires just Commons Engine 1.1.1 and a generated package."""
import json
import sys
from commons_engine import Engine, parse


def demonstrate(path):
    engine, files = Engine.open_product(path)
    rich = parse(files["registry.json"])
    report = {}
    for edition in ("old", "new"):
        result = engine.run("lookup", id=f"test/jobs/{edition}/X1")
        key = result["value"]["id"]
        row = rich[key]
        scope = row["values"]
        report[edition] = {
            "workflow": {"population": key, "label": row["label"]},
            "workload": {k: scope[k] for k in ("basis", "minimum", "maximum")},
            "observation": {k: scope[k] for k in ("frame", "low", "high", "geography")},
            "atlas": [engine.run(k, id=key, **{k: v}) for k, v in
                      dict(device="keyboard", experience="experienced", setting="lab",
                           geography="test-zone", assistive="switch").items()]
                     + [engine.run("window", id=key, day=120)],
            "mapping": row["mapping"], "alternatives": engine.run("successors", id=key)
        }
    return report


if __name__ == "__main__":
    print(json.dumps(demonstrate(sys.argv[1]), sort_keys=True, indent=2))

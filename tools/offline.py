"""Offline example. Requires just Commons Engine 1.1.1 and a generated package."""
import json
import sys
from commons_engine import Engine, parse


def usable(result, record):
    """A lookup preserves history even when a population cannot be reused."""
    ledger = result["trace"][0]["evidence"]
    refs = set(record["evidence"])
    for fact in record["facts"].values():
        refs.update(fact["evidence"])
    return (record["facts"]["active"]["value"] is True
            and all(ledger[ref]["status"] in {"supported", "provisional"} for ref in refs))


def demonstrate(path):
    engine, files = Engine.open_product(path)
    rich = parse(files["registry.json"])
    report = {}
    for edition in ("old", "new"):
        result = engine.run("lookup", id=f"test/jobs/{edition}/X1")
        record = result["value"]
        key = record["id"]
        if not usable(result, record):
            report[edition] = {"withheld": key, "status": result["status"], "trace": result["trace"]}
            continue
        row = rich[key]
        scope = row["values"]
        if (row["id"] != key or row["label"] != record["label"]
                or row["mapping"] != record["facts"]["mapping"]["value"]
                or any(scope.get(name) != fact["value"] for name, fact in record["facts"].items()
                       if name not in {"mapping", "kind"})):
            raise ValueError("inconsistent projection and registry")
        report[edition] = {
            "status": result["status"], "trace": result["trace"],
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

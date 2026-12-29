"""Run without network, external data or a trust grant."""
from pathlib import Path
from commons_engine import Engine, digest, encode, parse

root = Path(__file__).resolve().parent
path = root / "knowledge"
reader = Engine.open(path)
ledger = parse((root / "qualification/candidate.json").read_bytes())
if reader.identity != ledger["identity"] or reader.identity["approval"] is not None:
    raise SystemExit("Unexpected identity")
cases = parse((path / "cases.json").read_bytes())
for case in cases:
    name = case["operation"]
    result = reader.run(name, **case["inputs"])
    refs = ledger["operations"][name]["receipts"]
    expected = case["expect"]
    if (not any(row["result"] == digest(encode(result)) and row["category"] == case["case"] for row in refs)
            or result["status"] != expected["status"]
            or digest(encode(result["value"])) != expected.get("sha256", digest(encode(expected.get("value"))))):
        raise SystemExit(f"Unexpected result {name}")
operations = reader.describe()["operations"]
if (len(cases) != sum(len(r["receipts"]) for r in ledger["operations"].values())
        or {c["operation"] for c in cases} != set(operations)
        or digest(encode(cases)) != ledger["artifacts"]["knowledge/cases.json"]):
    raise SystemExit("Incomplete examples")
print(f"{len(cases)} cases across {len(operations)} operations reproduced without publication approval.")

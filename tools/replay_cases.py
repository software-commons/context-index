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
if len(cases) != 84 or len(set(case["operation"] for case in cases)) != 18:
    raise SystemExit("Incomplete examples")
print("84 cases across 18 operations reproduced without publication approval.")

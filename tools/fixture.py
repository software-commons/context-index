"""Entirely fictional fixtures and expected values, independent of engine execution."""
from pathlib import Path
import sys
from commons_engine import encode, digest
from context import DIMS, project, load_registry

ROOT = Path(__file__).resolve().parents[1]
A, B, C, D = ("a1" * 16, "b2" * 16, "c3" * 16, "d4" * 16)
SCENARIO = dict(device="keyboard", experience="experienced", setting="lab",
                geography="test-zone", assistive="switch", day=120)
BASIS = "enterprise/headcount/test-year"
FRAME = "test-roster"


def build(folder):
    folder = Path(folder)
    registry = folder / "entities"
    package = folder / "package"
    package.mkdir(parents=True)
    ledger = {"method": dict(locator="fixture/method", revision="1", status="policy")}
    bindings = {}
    for key, label, edition, code in [(A, "Old operators", "old", "X1"),
                                      (B, "Desk operators", "new", "X1"),
                                      (C, "Field operators", "new", "X2"),
                                      (D, "Contested", "new", "X3")]:
        values = dict(SCENARIO, owner="test", scheme="jobs", edition=edition, code=code,
                      start=100, end=200, minimum=10, maximum=50, basis=BASIS,
                      low=10, high=20, frame=FRAME, active=True)
        del values["day"]
        if key == C:
            values["setting"] = "field"
        if key == B:
            del values["assistive"]
        row = dict(id=key, claim=key, label=label, kind="population", aliases=[],
                   mapping="split" if key == A else "unmapped", successors=[B, C] if key == A else [],
                   values=values)
        if key == C:
            row["parent"] = B
        ledger[key] = dict(locator="fixture/" + key, revision="1",
                           status="conflicting" if key == D else "provisional")
        path = registry / key[:2] / (key + ".json")
        path.parent.mkdir(parents=True)
        path.write_bytes(encode(row))
        bindings[key] = digest(encode(row))
    rows = load_registry(registry, ROOT / "schemas/domain/entity.json", bindings)
    doc, raw = project(rows, ledger, ["method"], "0.1.0")
    (package / "knowledge.json").write_bytes(encode(doc))
    (package / "registry.json").write_bytes(raw)
    (folder / "cases.json").write_bytes(encode(cases()))
    return rows, doc


def expected_record(key):
    """Lookup oracle specified separately from the input builder and projection."""
    label, edition, code, edges = {
        A: ("Old operators", "old", "X1", [("successor", B), ("successor", C)]),
        B: ("Desk operators", "new", "X1", []),
        C: ("Field operators", "new", "X2", [("parent", B)]),
        D: ("Contested", "new", "X3", []),
    }[key]
    facts = dict(owner="test", scheme="jobs", edition=edition, code=code, kind="population",
                 mapping="split" if key == A else "unmapped", active=True, device="keyboard",
                 setting="field" if key == C else "lab", experience="experienced",
                 geography="test-zone", assistive=None if key == B else "switch",
                 basis="enterprise/headcount/test-year", minimum=10, maximum=50,
                 frame="test-roster", low=10, high=20, start=100, end=200)
    return dict(id=key, label=label, aliases=[code, f"test/jobs/{edition}/{code}"], evidence=[key],
                links=[dict(relation=rel, id=target, evidence=[key]) for rel, target in edges],
                facts={k: dict(value=v, evidence=[key]) for k, v in facts.items()})


def cases():
    out = []
    categories = ("positive", "negative", "boundary", "conflict")

    def four(name, samples):
        for category, (inputs, expected) in zip(categories, samples, strict=True):
            status = "conflicting" if category == "conflict" or name == "eligible" else "unqualified"
            if name == "lookup" and inputs["id"] == B:
                status = "unresolved"
            out.append(dict(operation=name, case=category, inputs=inputs,
                            expect=dict(status=status, value=expected)))

    four("lookup", [(dict(id=q), expected_record(k))
                    for q, k in [(A, A), (B, B), ("test/jobs/new/X2", C), (D, D)]])
    four("search", [(dict(query=q), ids) for q, ids in
                    [("field", [C]), ("absent", []), ("X1", [B, A]), ("Contested", [D])]])
    four("ancestors", [(dict(id=k), ids) for k, ids in [(C, [B]), (B, []), (A, []), (D, [])]])
    targets = [dict(link=dict(id=k, relation="successor", evidence=[A]), resolved=True, label=label)
               for k, label in [(B, "Desk operators"), (C, "Field operators")]]
    four("successors", [(dict(id=k), v) for k, v in [(A, targets), (B, []), (C, []), (D, [])]])
    for dim in DIMS:
        value = SCENARIO[dim]
        four(dim, [(dict(id=k, **{dim: v}), result) for k, v, result in
                   [(A, value, True), (A, "other", False), (A, value.upper(), False), (D, value, None)]])
    four("window", [(dict(id=k, day=v), result) for k, v, result in
                    [(A, 120, True), (A, 200, False), (A, 100, True), (D, 120, None)]])
    four("size", [(dict(id=k, count=v, basis=BASIS), result) for k, v, result in
                  [(A, 49, "inside"), (A, 50, "outside"), (A, 10, "inside"), (D, 10, None)]])
    four("overlap", [(dict(id=k, low=l, high=h, frame=FRAME), result) for k, l, h, result in
                     [(A, 11, 14, "contains"), (A, 19, 25, "partial"), (A, 20, 25, "disjoint"),
                      (D, 10, 20, None)]])
    four("eligible", [(dict(SCENARIO, **change), dict(matched=yes, excluded=no, unresolved=unknown))
                      for change, yes, no, unknown in [
                          ({}, [A], [C], [B, D]),
                          ({"experience": "novice"}, [], [A, B, C], [D]),
                          ({"day": 200}, [], [A, B, C], [D]),
                          ({"setting": "field"}, [C], [A, B], [D])]])
    return out


if __name__ == "__main__":
    build(sys.argv[1])

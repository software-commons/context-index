"""Preapproval examples reconstructed from selected claims and inspected tables.

Only identity allocation is supplied by the caller. No runtime or projection reads.
Conflict means a competing interpretation, scope or input, never invented evidence.
"""

from hashlib import sha256
import json


FRAME = "SUSB-2017-enterprise-employment"
BASIS = "enterprise-employment"


def _digest(value):
    line = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256((line + "\n").encode()).hexdigest()


def cases(doc, keys):
    out = []
    pos, neg, edge, clash = "positive", "negative", "boundary", "conflict"

    def record(name, case, expected, **inputs):
        value = expected
        status = "unresolved" if value is None or name in ("lookup", "bands") else "unqualified"
        expect = {"status": status}
        if name == "lookup":
            expect["sha256"] = _digest(value)
        else:
            expect["value"] = value
        out.append(dict(operation=name, case=case, inputs=inputs, expect=expect))

    # Code 04 has different bounds in the two SUSB tables. A negative
    # lookup control retains a nonaggregate flag and missing device facts.
    for case, table, code, label, lo, hi in [
        (pos, "annual", "03", "5 to 9", 5, 10),
        (neg, "annual", "04", "10 to 19", 10, 20),
        (edge, "detail", "26", "5000+", 5000, None),
        (clash, "detail", "04", "10 to 14", 10, 15),
    ]:
        scheme = "SUSB-" + table
        key = scheme + "-" + code
        uid = keys[key]
        alias = f"Census/{scheme}/2017/{code}"
        values = dict(kind="size", scheme=scheme, code=code, edition="2017", basis=BASIS,
                      frame=FRAME, minimum=lo, maximum=hi, open=hi is None, active=True,
                      aggregate=False, device=None, setting=None, geography=None, assistive=None,
                      days=None, speed=None, effective=None, undecided=None,
                      owner="Census", plan=None, exclusions=False, unknownText=None,
                      yes=[], no=[], metrics=[], either=[], both=[], codes=[], codeFields=[], available=[], withheld=[])
        row = dict(id=uid, label=label, links=[], evidence=[uid], aliases=sorted([key, alias, code]),
                   facts={k: dict(value=v, evidence=[uid]) for k, v in values.items()})
        record("lookup", case, row, id={pos: uid, neg: key, edge: key.lower(), clash: alias}[case])

    labels = {
        "SOC-2010-15-1151": "Computer User Support Specialists",
        "SOC-2018-15-1232": "Computer User Support Specialists",
        "SOC-2010-15-1199": "Computer Occupations, All Other",
        "SOC-2010-15-1132": "Software Developers, Applications",
        "SOC-2010-15-1133": "Software Developers, Systems Software",
        "SOC-2018-15-1252": "Software Developers",
        "SOC-2018-15-1253": "Software Quality Assurance Analysts and Testers",
        "onet-15-1252.00": "Software Developers",
        "onet-15-2051.00": "Data Scientists",
        "onet-15-2051.01": "Business Intelligence Analysts",
        "onet-15-2051.02": "Clinical Data Managers",
        "study-1": ("Rempel et al. tested 24 experienced split-keyboard typists under seven laboratory "
                    "conditions on a KeyOvation GTU-0077 modified to open wider and provide two wrist supports."),
        "study-3": ("The AAC laboratory participant used a Tobii I-16 with integrated eye tracker and "
                    "prediction history cleared for testing. The field participant used a PCEye Mini IS4 "
                    "with a Surface tablet and retained prediction history."),
    }
    old, new = "SOC-2010-15-1151", "SOC-2018-15-1232"
    apps, systems = "SOC-2010-15-1132", "SOC-2010-15-1133"
    dev, qa = "SOC-2018-15-1252", "SOC-2018-15-1253"
    ext, science = "onet-15-1252.00", "SOC-2018-15-2051"
    profiles = ["onet-15-2051.00", "onet-15-2051.01", "onet-15-2051.02"]
    record("search", pos, [keys[apps]], query="soc-2010-15-1132")
    record("search", neg, [], query="SUSB-annual-26")
    record("search", edge, [keys[ext]], query="15-1252.00")
    record("search", clash, sorted([keys[new], keys[old], keys["onet-15-1232.00"]]), query="computer USER support specialists")

    def links(op, relation, examples):
        for case, source, targets in examples:
            expected = []
            for target in sorted(targets, key=keys.get):
                pair = [keys[source], keys[target]]
                if relation in ("predecessor", "profile"):
                    pair.reverse()
                link = dict(id=keys[target], relation=relation, evidence=pair)
                expected.append(dict(label=labels[target], resolved=True, link=link))
            record(op, case, expected, id=keys[source])

    links("successors", "successor", [
        (pos, old, [new]), (neg, new, []), (edge, apps, [dev, qa]), (clash, systems, [dev, qa])])
    links("predecessors", "predecessor", [
        (pos, new, [old]), (neg, old, []), (edge, qa, [apps, systems, "SOC-2010-15-1199"]), (clash, dev, [apps, systems])])
    links("profiles", "profile", [
        (pos, dev, [ext]), (neg, ext, []), (edge, apps, []), (clash, science, profiles)])
    links("protocol", "protocol", [
        (pos, "study-0", ["study-1"]), (neg, "study-1", []),
        (edge, "study-2", ["study-3"]), (clash, "study-3", [])])
    for case, source, parent in [(pos, ext, dev), (neg, dev, None),
                                 (edge, profiles[-1], science), (clash, apps, None)]:
        record("hierarchy", case, [keys[parent]] if parent else [], id=keys[source])

    band = keys["SUSB-annual-04"]
    for case, count, basis, edition, expected in [
        (pos, 19, BASIS, "2017", "inside"), (neg, 9, BASIS, "2017", "outside"),
        (edge, 10, BASIS, "2017", "inside"), (edge, 20, BASIS, "2017", "outside"),
        (clash, 10, BASIS, "2018", "incompatible"), (clash, 10, "receipts", "2017", "incompatible"),
        (neg, -1, BASIS, "2017", "invalid"),
    ]:
        record("size", case, expected, id=band, count=count, basis=basis, edition=edition)
    record("size", edge, "inside", id=keys["SUSB-detail-26"], count=5000, basis=BASIS, edition="2017")

    # Independently enumerate annual 01..09 and detailed 01..26, including totals.
    universe = set(keys.values())
    sizes = {keys[f"SUSB-{t}-{n:02}"] for t, stop in [("annual", 10), ("detail", 27)]
             for n in range(1, stop)}
    for case, count, basis, edition, annual, detail in [
        (pos, 15, BASIS, "2017", (1, 4, 5, 8), (1, 5, 6, 19)),
        (neg, -1, BASIS, "2017", (), ()),
        (edge, 500, BASIS, "2017", (1, 9), (1, 20)),
        (clash, 15, "receipts", "2017", (), ()),
        (clash, 15, BASIS, "2018", (), ()),
    ]:
        matches = {keys[f"SUSB-{t}-{n:02}"] for t, codes in [("annual", annual), ("detail", detail)]
                   for n in codes}
        eligible = sizes if matches else set()
        record("bands", case, dict(matched=sorted(matches), excluded=sorted(eligible - matches),
                                  unresolved=sorted(universe - eligible)),
               count=count, basis=basis, edition=edition)

    for case, lo, hi, frame, result in [
        (pos, 11, 19, FRAME, "contains"), (neg, 20, 23, FRAME, "disjoint"),
        (edge, 10, 20, FRAME, "equal"), (clash, 10, 20, "SUSB-2018-enterprise-employment", "unknown"),
        (pos, 9, 21, FRAME, "within"), (edge, 9, 11, FRAME, "partial"),
        (neg, 11, 11, FRAME, "invalid"), (neg, -1, 1, FRAME, "invalid"),
    ]:
        record("overlap", case, result, id=band, lower=lo, upper=hi, frame=frame)

    keyboard, aac = keys["study-0"], keys["study-2"]
    for name, target, match, mismatch, variant, other in [
        ("device", keyboard, "modified-GTU-0077", "SKR-4200U", "GTU-0077", aac),
        ("setting", keyboard, "laboratory", "field", "Laboratory", aac),
        ("geography", keys["ci01-state-ca"], "US-CA", "US-NY", "CA", keys["ci01-nation"]),
        ("assistive", aac, "eye-gaze-AAC", "switch", "AAC", keyboard),
    ]:
        for case, uid, value, result in [(pos, target, match, True), (neg, target, mismatch, False),
                                         (edge, target, variant, False if name == "device" else None), (clash, other, match, None)]:
            record(name, case, result, id=uid, **{name: value})
    for name, floor in [("days", 3), ("speed", 40)]:
        for case, uid, amount, result in [(pos, keyboard, floor+1, True), (neg, keyboard, floor-1, False),
                                         (edge, keyboard, floor, True), (clash, aac, floor, None)]:
            record(name, case, result, id=uid, **{name: amount})
    for case, uid, injury, difficulty, result in [
        (pos, keyboard, False, False, True), (neg, keyboard, True, False, False),
        (edge, keyboard, False, True, False), (clash, keyboard, True, True, False),
        (clash, aac, False, False, None),
    ]:
        record("exclusions", case, result, id=uid, injury=injury, difficulty=difficulty)
    for case, target, day, result in [
        (pos, "ci01-delay", 20180117, True), (neg, "ci01-delay", 20170319, False),
        (edge, "ci01-delay", 20170321, True), (clash, "ci01-delay", 20170320, False),
        (edge, "ci01-delay", 20180118, True), (clash, "ci01-original", 20170321, None),
    ]:
        record("effective", case, result, id=keys[target], day=day)
    from additional import examples
    examples(record, keys)
    return out

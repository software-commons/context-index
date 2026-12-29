"""Frozen independent examples supplemented by exhaustive projection and mutation checks."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

from commons_engine import DataError, Engine, digest, encode, parse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from client import conditions, checklist, demonstrate
from product import project
from applicability import catalog


def read(name):
    return parse((ROOT / name).read_bytes())


# Each row follows the independent study oracle in order. @ selects the access record.
# Unestablished questions are tested with the nearest facts, never invented thresholds.
STUDIES = {
    "study-0": [
        ("injury-sites-clear", {"current-arm-injury": True}),
        ("injury-sites-clear", {"current-neck-injury": False, "current-back-injury": False}),
        ("configuration-a-net-10min", {"configuration-a-net-10min": 40}),
        ("difficulty-typing-entire-day", {"configuration-a-net-10min": 62}),
        ("split-experience", {"split-experience": 2})],
    "study-2": [
        ("@field-setup", {"field-pceye-mini-is4-surface": True, "retained-prediction": True}),
        ("@laboratory-setup", {"laboratory-i16": True, "cleared-prediction": False}),
        ("@field-setup", {"field-pceye-mini-is4-surface": True}),
        ("everyday-eye-tracking-communication", {"everyday-eye-tracking-communication": False}),
        ("cognitive-cutoff", {}), ("@software-identity", {})],
    2: [("novice", {"novice-right-handed": True, "headset-experience": True, "novice-pilot": False}),
        ("novice", {"novice-right-handed": True, "novice-pilot": True}), ("expert", {})],
    4: [("@initial-classification", {"initial-classification": True}), ("prior-bci", {"prior-bci": True}),
        ("prior-bci", {"qwerty-familiar": True}), ("@initial-classification", {"initial-classification": False})],
    6: [("women-small", {"women-right-middle-length": 771, "women-right-pip-breadth": 200}),
        ("women-small", {"women-right-middle-length": 771, "women-right-pip-breadth": 192}),
        ("women-small", {"women-right-middle-length": 772, "women-right-pip-breadth": 194}),
        ("men-large", {"men-right-pip-breadth": 224}), ("men-large", {"men-right-middle-length": 836})],
    7: [("self-reported-40-wpm-ability", {"self-reported-40-wpm-ability": True}),
        ("self-reported-40-wpm-ability", {}), ("@experiment-1", {"experiment-1": False})],
    8: [("large", {"middle-length": 860, "pip-breadth": 230}),
        ("large", {"middle-length": 837, "pip-breadth": 224}),
        ("reported-current-upper-extremity-musculoskeletal-disorder", {}),
        ("reported-current-upper-extremity-musculoskeletal-disorder",
         {"reported-current-upper-extremity-musculoskeletal-disorder": True})],
    13: [("standard-use", {"standard-use": 20}), ("phalen-tinel", {}),
         ("exclusions-clear", {"anti-inflammatory-use": True}), ("exclusions-clear", {"arthritis": False}),
         ("standard-use", {"standard-use": 18})],
    20: [("conventional-use", {"conventional-use": 120}), ("conventional-use", {"conventional-use": 60}),
         ("minimum-history", {"typing-job-history": 1}), ("diagnosis", {"carpal-tunnel-screened": True})],
    31: [("comparison", {"parent-confirms-no-diagnosed-learning-difficulties": True,
                         "parent-confirms-no-other-special-needs": True}),
         ("comparison", {"parent-confirms-no-gifted-identification": False}),
         ("dyslexia-arm-official-reading-certification", {"dyslexia-arm-official-reading-certification": True}),
         ("prior-touch-typing", {"prior-touch-typing": False}), ("technical-data-loss", {})],
    32: [("qwerty-use", {"qwerty-use": 3}), ("qwerty-use", {"qwerty-use": 4}),
         ("day-band", {}), ("language", {}),
         ("exclusions-clear", {"concurrent-compressive-neuropathy-same-limb": True}),
         ("exclusions-clear", {}), ("smartphone", {"daily-smartphone-communication": True,
                                                   "daily-smartphone-recreation": False}),
         ("hand", {"writing-hand-cts": True, "dominant-hand-cts": False})],
    34: [("@session", {"residence": True, "intracortical": True, "attempted-finger-movement": True, "qwerty-mapping": True}),
         ("new-session-contributor", {"new-session-contributor": False}),
         ("@session", {"residence": True, "intracortical": False}), ("trial-eligibility", {})],
    42: [("method", {"consistent-alphabetic-japanese-input": True, "touch-typing": False}),
         ("touch-typing", {"touch-typing": True}), ("native-japanese", {"college-student": True})],
    46: [("laptop-touch-10min", {"laptop-touch-10min": 3500}),
         ("prior-week-maximum-lift", {"prior-week-maximum-lift": 5000}),
         ("same-regions-nonspecific-pain-six-months", {"same-regions-nonspecific-pain-six-months": True}),
         ("neck-back-buttocks-extremities-musculoskeletal-history", {}), ("laptop-touch-10min", {})],
    47: [("naive", {"prior-eye-tracker": True}), ("naive", {"prior-gaze-keyboard": False}),
         ("normal-or-corrected-vision", {"normal-or-corrected-vision": True}), ("overlap", {})],
    66: [("self-reported-40-wpm-ability", {"self-reported-40-wpm-ability": True}),
         ("self-reported-40-wpm-ability", {}), ("@experiment-1", {"experiment-1": False})],
    69: [("self-reported-ability", {"self-reported-ability": 40}),
         ("formal-training", {"formal-training": False, "self-reported-ability": 80}),
         ("self-reported-ability", {})],
    74: [("@interface", {"head-movement": True, "pressure-input": True}), ("reported-able-bodied", {}),
         ("@interface", {"head-movement": True, "pressure-input": False}), ("prior-use", {})],
    75: [("@regular-and-alternative-text-entry", {"regular-and-alternative-text-entry": True}),
         ("reported-disability", {"reported-disability": True}), ("experience", {}),
         ("@regular-and-alternative-text-entry", {"regular-and-alternative-text-entry": False})],
    77: [("@qwerty-reference-last", {"qwerty-reference-last": True}),
         ("history", {"speech-impairment-history": True}), ("history", {"motor-impairment-history": False}),
         ("@qwerty-reference-last", {"qwerty-reference-last": False}),
         ("qwerty-familiar", {"reported-english-proficiency": True})],
}
for number, threshold in [(18, 45), (19, 40)]:
    STUDIES[number] = [("performance", {"touch-ability": threshold, "errors": 500}),
                       ("performance", {"touch-ability": 42, "errors": 500}), ("errors", {"errors": 501}),
                       ("past-upper-extremity-disorder", {}),
                       ("past-upper-extremity-disorder", {"past-upper-extremity-disorder": True})]


class Applicability(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = read("knowledge/knowledge.json")
        cls.engine = Engine.open(ROOT / "knowledge")
        cls.rows = read("knowledge/context.json")
        cls.keys = {r["data"]["key"]: uid for uid, r in cls.rows.items()}
        cls.plans = catalog(cls.rows, cls.keys)

    def test_studies(self):
        audit = read("tests/oracles/studies.json")
        self.assertEqual(audit["snapshot"], digest(encode(self.rows)))
        mapped = {f"protocol-{n}-cohort" if isinstance(n, int) else n: v for n, v in STUDIES.items()}
        self.assertEqual(set(mapped), {s["keys"][0] for s in audit["studies"]})
        for study in audit["studies"]:
            key, access = study["keys"]
            self.assertEqual(self.plans[key]["pair"], access)
            for case, (term, inputs) in zip(study["cases"], mapped[key], strict=True):
                target = access if term.startswith("@") else key
                term = term.lstrip("@")
                with self.subTest(study=target, term=term, scenario=case["value"]):
                    metrics = self.plans[target]["measures"]
                    scenario = {k: dict(amount=v, unit=metrics[k]["unit"]) if k in metrics else v
                                for k, v in inputs.items()}
                    result = checklist(self.engine, target, scenario)
                    if term in result["results"]:
                        actual = result["results"][term]["condition"]
                    else:
                        self.assertTrue(result["manual"])
                        answer = self.engine.run("attribute", id=target, term=term, present=True)
                        self.assertIsNone(answer["value"])
                        actual = "unresolved"
                    self.assertEqual(actual, {"unknown": "unresolved", "match": "matched",
                                              "contradicted": "contradicted"}[case["expected"]])

    def test_independent_nonstudy_inventory(self):
        expected = read("tests/oracles/scope.json")
        self.assertEqual(set(expected), set(self.keys) - {k for k in self.keys
                         if k.startswith(("protocol-", "study-"))})
        for key, ref in expected.items():
            uid = self.keys[key]
            row = self.rows[uid]
            data = row["data"]
            self.assertEqual((row["sha256"], uid), (ref["sha256"], ref["id"]))
            if ref["kind"] == "size":
                for inside, counts in [(True, ref["yes"]), (False, ref["no"])]:
                    for count in counts:
                        value = self.engine.run("size", id=uid, count=count, basis="enterprise-employment",
                                                edition="2017")["value"]
                        self.assertEqual(value, "inside" if inside else "outside")
            if "links" in ref:
                self.assertEqual(data["links"], ref["links"])
                edges = self.engine.run("successors", id=uid)["value"]
                self.assertEqual({e["link"]["id"] for e in edges}, {self.keys[k] for k in data["successors"]})
            if "parent" in ref:
                self.assertEqual(self.engine.run("hierarchy", id=uid)["value"], [self.keys[ref["parent"]]])
                self.assertEqual((len(data["skills"]), len(data["tasks"])), (ref["ratings"], ref["tasks"]))
                for task in data["tasks"]:
                    self.assertTrue(self.engine.run("profile-item", id=uid, item="task/" + task["Task ID"])["value"])
                for rating in data["skills"]:
                    scale, element = rating["Scale ID"], rating["Element ID"]
                    visible = scale == "IM" or element not in ref["withholdLV"]
                    self.assertIs(self.engine.run("profile-item", id=uid, item=scale + "/" + element)["value"], visible)
            if "code" in data:
                query = {k: data[k] for k in ("owner", "scheme", "edition", "code")}
                self.assertTrue(self.engine.run("code", id=uid, **query)["value"])
                query["edition"] = "other"
                self.assertIsNone(self.engine.run("code", id=uid, **query)["value"])
            else:
                self.assertIn(key, self.plans)
                self.assertTrue(ref["expect"] if "expect" in ref else ref["kind"] == "frame")

    def test_limits_and_truth_tables(self):
        for key, plan in self.plans.items():
            for term in plan["yes"] + plan["no"]:
                for state in (True, False):
                    answer = self.engine.run("attribute", id=key, term=term, present=state)
                    self.assertIs(answer["value"], state == (term in plan["yes"]))
                    self.assertIn(self.keys[key], answer["trace"][0]["evidence"])
            for term, bound in plan["measures"].items():
                args = dict(id=key, term=term, amount=bound["low"], unit="other")
                self.assertIsNone(self.engine.run("measure", **args)["value"])
                args["unit"] = bound["unit"]
                for amount in [bound["low"], bound["high"], *bound["uncertain"]]:
                    if amount is None or (args["unit"] == "YYYYMMDD" and amount == 0):
                        continue
                    args["amount"] = amount
                    self.assertIs(self.engine.run("measure", **args)["value"],
                                  None if amount in bound["uncertain"] else True)
            for term, (logic, _, _) in plan["groups"].items():
                states = ["contradicted", "unresolved", "matched"]
                for a in range(3):
                    for b in range(3):
                        expected = [False, None, True][(min if logic == "all" else max)(a, b)]
                        self.assertIs(self.engine.run("clause", id=key, term=term, left=states[a],
                                                      right=states[b])["value"], expected)

    def test_partial_and_malformed(self):
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            checklist(self.engine, "study-0", {"current-arm-injury": True,
                                              "current-head-neck-back-arm-injury": False})
        self.assertIn("skr-4200u-practice", self.plans["study-0"]["observed"])
        self.assertNotIn("skr-4200u-practice", self.plans["study-1"]["yes"])
        self.assertIn("italian-tertiary-center", self.plans["protocol-32-cohort"]["observed"])
        self.assertNotIn("italian-tertiary-center", self.plans["protocol-32-access"]["yes"])
        for a in (True, False, None):
            for b in (True, False, None):
                result = conditions(self.engine, "study-0", {"exclusions": {"injury": a, "difficulty": b}})
                self.assertEqual(result["exclusions"]["condition"], "contradicted" if a or b else
                                 "unresolved" if None in (a, b) else "matched")
                self.assertEqual(result["geography"]["condition"], "unresolved")
        for wrong in [{"exclusions": {"injury": 1}}, {"size": {}}, {"overlap": {}}]:
            with self.assertRaises(ValueError):
                conditions(self.engine, "study-0", wrong)
        for name, args in [("days", {"days": 3}), ("speed", {"speed": 100}),
                           ("exclusions", {"injury": True}), ("device", {"device": "standard"})]:
            result = conditions(self.engine, "study-2", {name: args})[name]
            self.assertEqual(result["condition"], "unresolved")
            self.assertNotIn("keyboard", result["reason"].lower())
            self.assertNotIn(self.keys["study-0"], result["evidence"][0]["evidence"])

    def test_renewed_record_without_branching(self):
        # Synthetic extension of a reviewed shape. Never supplied to a publication build.
        import tempfile
        from unittest.mock import patch
        rows, keys, plans = deepcopy(self.rows), dict(self.keys), deepcopy(self.plans)
        original = rows[keys["ci01-workplace"]]
        uid = "abc0" * 8
        extra = deepcopy(original)
        extra["data"]["key"] = "unrelated-new-name"
        extra["id"] = uid
        rows[uid] = extra
        keys[extra["data"]["key"]] = uid
        plans["unrelated-new-name"] = dict(plans["ci01-workplace"], yes=["new-feature"],
                                            groups={}, measures={}, no=[])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            for key, spec in plans.items():
                identity = keys[key]
                folder = path / identity[:2]
                folder.mkdir(exist_ok=True)
                (folder / f"{identity}.json").write_bytes(encode(spec))
            added = path / uid[:2] / f"{uid}.json"
            with patch("product.catalog", lambda r, k: catalog(r, k, path)):
                doc, _ = project(rows, keys, self.doc["source"], "1.1.0")
            result = checklist(Engine(doc), uid, {"new-feature": True})
            self.assertEqual(result["results"]["new-feature"]["condition"], "matched")
            self.assertEqual(self.rows[keys["ci01-workplace"]], original)
            for mutation in [dict(claim_sha256="0"*64), dict(groups={"bad": ["all", "bad", "new-feature"]}),
                             dict(no=["new-feature"])]:
                plans["unrelated-new-name"].update(mutation)
                added.write_bytes(encode(plans["unrelated-new-name"]))
                with self.assertRaises(ValueError):
                    catalog(rows, keys, path)
                plans["unrelated-new-name"].update(claim_sha256=original["sha256"], no=[], groups={})

    def test_operations(self):
        cache = {None: self.engine}
        a, b = "SUSB-annual-04", "SUSB-detail-04"

        def trial(case):
            op, args, mutation = case["op"], case["args"], case["mutation"]
            if mutation not in cache:
                doc = deepcopy(self.doc)
                if mutation == "retire":
                    row = next(r for r in doc["records"] if r["id"] == self.keys[b])
                    row["facts"]["active"]["value"] = False
                else:
                    key = self.keys[b if mutation == "withdraw-band" else "study-1"]
                    doc["evidence"][key]["status"] = "conflicting" if mutation == "conflict" else "withdrawn"
                cache[mutation] = Engine(doc)
            reader = cache[mutation]
            if op == "demo":
                replay = demonstrate(ROOT / "knowledge")["replay"]
                candidates = replay["2018"]["developer"]["candidates"]
                return {c["id"] for c in candidates} == {self.keys["SOC-2018-15-1252"], self.keys["SOC-2018-15-1253"]}
            if op in ("client", "omitted"):
                answers = conditions(reader, "study-0", args)
                return answers["geography" if op == "omitted" else next(iter(args))]["condition"]
            answer = reader.run(op, **args)
            self.assertTrue(answer["explanation"] and answer["trace"])
            self.assertNotEqual(answer["status"], "qualified")
            value = answer["value"]
            if op == "lookup":
                return value["id"]
            if op == "search":
                return sorted(value)
            if op == "bands":
                return [next(k for k in value if self.keys[key] in value[k]) for key in (a, b)]
            if op in ("profiles", "successors", "predecessors", "protocol"):
                return sorted(x["link"]["id"] for x in value)
            return value

        for example in read("tests/oracles/operations.json"):
            with self.subTest(example=example):
                try:
                    actual = trial(example)
                except ValueError:
                    actual = "reject"
                expected = example["want"]
                if expected == "withhold":
                    self.assertIn(actual, (None, "reject", "unknown", "inapplicable", "invalid"))
                elif expected == "reject" and example["op"] == "effective":
                    # Common expressions have no raise operator. Check both failure interfaces.
                    self.assertIsNone(actual)
                    with self.assertRaises(ValueError):
                        conditions(self.engine, example["args"]["id"], {"effective": {"day": example["args"]["day"]}})
                else:
                    self.assertEqual(actual, expected)

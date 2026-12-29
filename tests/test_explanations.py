"""Synthetic caller inputs. No new admissions or participant facts."""
from pathlib import Path
import sys
import unittest

from commons_engine import Engine, digest, parse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from client import checklist, conditions


def read(name):
    return parse((ROOT / name).read_bytes())


def refs(trace):
    return {key: entry for part in trace for key, entry in part["evidence"].items()}


class Explanations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader = Engine.open(ROOT / "knowledge")
        cls.plans = {file.stem: parse(file.read_bytes())
                     for file in (ROOT / "registry/conditions").rglob("*.json")}

    def test_independent_scenarios(self):
        raw = (ROOT / "tests/oracles/explanations.json").read_bytes()
        self.assertEqual(digest(raw), "3fad87528e69e77a652075364a6b7695643ee3c660f16c67c9f7b07f4c43af61")
        oracle = parse(raw)
        self.assertEqual(len(oracle["cases"]), 34)
        for case in oracle["cases"]:
            key, inputs = case["record"], case["scenario"]
            uid = oracle["evidence"][key]
            with self.subTest(case=case):
                if case.get("reject"):
                    with self.assertRaises(ValueError):
                        checklist(self.reader, key, inputs)
                    continue
                if case.get("withdraw"):
                    doc = read("knowledge/knowledge.json")
                    doc["evidence"][uid]["status"] = "withdrawn"
                    answer = checklist(Engine(doc), key, inputs)
                    self.assertEqual(answer["state"], "unavailable")
                    self.assertEqual(answer["results"], {})
                    self.assertEqual(refs(answer["evidence"])[uid]["status"], "withdrawn")
                    continue
                legacy = case.get("interface") == "conditions"
                answers = (conditions(self.reader, key, inputs) if legacy else
                           checklist(self.reader, key, inputs)["results"])
                for term, verdict in case["expect"].items():
                    item = answers[term]
                    self.assertEqual(item["condition"], verdict)
                    self.assertEqual(item["supplied"], inputs.get(term))
                    self.assertEqual(refs(item["evidence"])[uid]["locator"], "sces:claim/c-" + uid)
                    if "missing" in case:
                        self.assertEqual(item["missing"], case["missing"])
                    expected = (oracle["expected"] | oracle["overrides"].get(key, {}))[term]
                    if isinstance(expected, list):
                        if isinstance(expected[0], str):
                            expected = dict(logic=expected[0], terms=expected[1:])
                        else:
                            expected = dict(low=expected[0], high=expected[1], unit=expected[2],
                                            uncertain=expected[3] if len(expected) > 3 else [])
                    self.assertEqual(item["expected"], expected)
                    if "discover" in case:
                        self.assertTrue(set(case["discover"]) <= item["checklist"].keys())
                        self.assertEqual(item["checklist"]["touch-ability"]["expected"]["unit"], "wpm")
                        self.assertEqual(item["checklist"]["errors"]["expected"]["high"], 500)
                        self.assertEqual(item["checklist"]["performance"]["expected"],
                                         dict(logic="all", terms=["touch-ability", "errors"]))
                        self.assertEqual(item["role"], "unsupported")
                    else:
                        role = "description" if term in oracle["description"] else "condition"
                        self.assertEqual(item["role"], role)

    def test_all_terms(self):
        self.assertEqual(len(self.plans), 64)
        for uid, plan in self.plans.items():
            empty = checklist(self.reader, uid, {})["results"]
            for term, item in empty.items():
                self.assertIsNone(item["supplied"])
                self.assertEqual(item["condition"], "unresolved")
                self.assertTrue(item["missing"])
                self.assertEqual(refs(item["evidence"])[uid]["status"], "supported")
                if term in plan["groups"]:
                    logic, a, b = plan["groups"][term]
                    self.assertEqual(item["expected"], dict(logic=logic, terms=[a, b]))
                    self.assertEqual(item["components"], {a: "unresolved", b: "unresolved"})
                    self.assertIn("Derived", item["reason"])
                    continue
                self.assertIn("unknown", item["reason"])
                role = "description" if term in plan.get("observed", []) else "condition"
                self.assertEqual(item["role"], role)
                if term in plan["measures"]:
                    bounds = plan["measures"][term]
                    self.assertEqual(item["expected"], bounds)
                    for amount, unit in [(bounds["low"], "incompatible"),
                                         *((n, bounds["unit"]) for n in bounds["uncertain"])]:
                        value = dict(amount=amount, unit=unit)
                        result = checklist(self.reader, uid, {term: value})["results"][term]
                        self.assertEqual(result["condition"], "unresolved")
                        self.assertEqual(result["supplied"], value)
                        self.assertEqual(result["expected"], bounds)
                        self.assertIn("Incompatible" if unit == "incompatible" else "Disputed", result["reason"])
                        self.assertIn(uid, refs(result["evidence"]))
                    continue
                expected = term in plan["yes"]
                for flag in (False, True):
                    result = checklist(self.reader, uid, {term: flag})["results"][term]
                    self.assertIs(result["expected"], expected)
                    self.assertIs(result["supplied"], flag)
                    self.assertEqual(result["role"], role)
                    self.assertEqual(result["condition"], "matched" if flag == expected else "contradicted")
                    self.assertIn("present" if expected else "absent", result["reason"])
                    self.assertIn("Supplied answer was " + ("yes" if flag else "no"), result["reason"])
                    self.assertEqual(refs(result["evidence"])[uid]["status"], "supported")
                    self.assertIn("operation_sha256", result)


    def test_withdrawal_and_pair_scope(self):
        for relation in ("population", "protocol"):
            doc = read("knowledge/knowledge.json")
            pairs = [(r["id"], link["id"]) for r in doc["records"] for link in r["links"]
                     if link["relation"] == relation]
            self.assertEqual(len(pairs), 22)
            for _, other in pairs:
                doc["evidence"][other]["status"] = "withdrawn"
            reader = Engine(doc)
            for uid, other in pairs:
                unavailable = checklist(reader, other, {})
                self.assertEqual(unavailable["state"], "unavailable")
                self.assertEqual(unavailable["results"], {})
                absent = conditions(reader, other, {"speed": {"speed": 45}})["speed"]
                self.assertNotIn("checklist", absent)
                self.assertIsNone(absent["expected"])
                scoped = checklist(reader, uid, {})
                self.assertIsNone(scoped["manual"])
                self.assertEqual(refs(scoped["manual_evidence"])[other]["status"], "withdrawn")
                self.assertEqual(refs(scoped["manual_evidence"])[uid]["status"], "supported")
            if relation == "protocol":
                inputs = {"setting": {"setting": "laboratory"}, "device": {"device": "standard"}}
                for field in inputs:
                    live = conditions(self.reader, "study-0", inputs)[field]
                    self.assertEqual(live["role"], "description")
                    self.assertEqual(set(live["sources"]), set(refs(live["evidence"])) - {"policy"})
                    withheld = conditions(reader, "study-0", inputs)[field]
                    self.assertEqual(withheld["condition"], "unresolved")
                    self.assertIsNone(withheld["expected"])
                self.assertEqual(conditions(reader, "study-0", {"exclusions": {"injury": True}})
                                 ["exclusions"]["condition"], "contradicted")

    def test_receipts_and_isolation(self):
        for first, second in ((True, False), (False, True), (False, False), (True, True)):
            args = dict(injury=first, difficulty=second)
            result = conditions(self.reader, "study-0", {"exclusions": args})["exclusions"]
            self.assertEqual(result["supplied"], args)
            self.assertEqual(result["condition"], "contradicted" if first or second else "matched")
            for k, value in args.items():
                self.assertIs(result["operands"][k]["supplied"], value)
                self.assertIs(result["operands"][k]["expected"], False)
        screen = conditions(self.reader, "study-0", {"speed": {"speed": 40}})["speed"]
        self.assertEqual(screen["term"], "configuration-a-net-10min")
        self.assertEqual(screen["expected"]["unit"], "wpm")
        for bad in (1, "false", []):
            with self.assertRaises(ValueError):
                checklist(self.reader, "protocol-18-cohort", {"touch-typist": bad})
        direct = conditions(self.reader, "protocol-18-cohort", {
            "measure": dict(term="touch-ability", amount=45, unit="wpm"),
            "attribute": dict(term="past-upper-extremity-disorder", present=True)})
        self.assertEqual(direct["measure"]["expected"]["low"], 45)
        self.assertIs(direct["attribute"]["expected"], False)
        self.assertIs(direct["attribute"]["supplied"]["present"], True)
        self.assertEqual(direct["attribute"]["condition"], "contradicted")

    def test_register(self):
        ledger = read("qualification/candidate.json")
        expected = {"classification": 31, "crosswalk": 28, "work-requirement": 38,
                    "organization": 36, "place-time": 11, "access": 30, "cohort": 22, "applicability": 0}
        self.assertEqual({k: len(v) for k, v in ledger["predicates"].items()}, expected)
        self.assertCountEqual([uid for ids in ledger["predicates"].values() for uid in ids],
                              ledger["bindings"].keys())
        for uid, plan in self.plans.items():
            binding = ledger["bindings"][uid]
            link = binding["comparison"]
            self.assertEqual(read(link["plan"]), plan)
            self.assertEqual(plan["claim_sha256"], binding["digest"])
            self.assertTrue(binding["sources"])
            self.assertIn(uid, link["manual"])
            for other in link["manual"]:
                self.assertEqual(set(ledger["bindings"][other]["comparison"]["manual"]), set(link["manual"]))
            answer = checklist(self.reader, uid, {})
            self.assertTrue(set(link["manual"]) <= refs(answer["manual_evidence"]).keys())
            for result in answer["results"].values():
                self.assertEqual(result["claim_sha256"], binding["digest"])

    def test_internal_keys_are_not_publisher_codes(self):
        inputs = {"code": dict(owner="BLS", scheme="SOC", edition="2018", code="15-2011")}
        for uid, record in read("knowledge/context.json").items():
            answer = conditions(self.reader, uid, inputs)["code"]
            data = record["data"]
            if "code" in data:
                self.assertEqual(answer["expected"], {k: data[k] for k in inputs["code"]})
                self.assertEqual(answer["role"], "description")
            else:
                self.assertIsNone(answer["expected"])
                self.assertEqual(answer["role"], "unsupported")
                self.assertEqual(answer["condition"], "unresolved")
                self.assertNotIn(data["key"], answer["reason"])

    def test_profile_dispositions(self):
        counts = {"available": 0, "withheld": 0}
        for uid, record in read("knowledge/context.json").items():
            data = record["data"]
            if data["kind"] != "profile":
                continue

            def ask(item):
                return conditions(self.reader, uid, {"profile-item": {"item": item}})["profile-item"]

            missing = ask("bogus")
            self.assertEqual(missing["condition"], "unresolved")
            self.assertIsNone(missing["expected"])
            self.assertNotIn("disposition", missing)
            for item in data["skills"]:
                blocked = item["Not Relevant"] == "Y" or item["Recommend Suppress"] == "Y"
                state = "withheld" if blocked else "available"
                result = ask(item["Scale ID"] + "/" + item["Element ID"])
                self.assertEqual(result["disposition"], state)
                self.assertIn("disposition is " + state, result["reason"])
                self.assertEqual(result["condition"], "contradicted" if blocked else "matched")
                counts[state] += 1
        self.assertEqual(counts, {"available": 2048, "withheld": 122})

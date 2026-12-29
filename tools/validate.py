"""Check index adoption independently of the reusable evidence validator."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = "ab26f278422772f2d9e5d4dd016407d14372a710"
BUNDLE = "14da3f31f697ab828d4a4560f060dbe511861020db54bea7bc531e20ea0855ce"
STANDARD = "2db0a594e7dbc50c62659c9e306e9c2e3c48a0da"
ENGINE = "a86b40ced8a6c064b47033a14bcfcbd16f16a35f"


def validate():
    adoption = json.loads((ROOT / "sces/adoption.json").read_bytes())
    if adoption["repository"] != "software-commons/context-index" or adoption["policy_sha256"] != BUNDLE:
        raise ValueError("wrong repository or evidence bundle")
    required = set("classification crosswalk work-requirement organization place-time access cohort applicability".split())
    if not required <= adoption["predicates"].keys():
        raise ValueError("missing predicate")
    for predicate in adoption["predicates"].values():
        if not predicate["targeted_review"] or "edition" not in predicate["scope_dimensions"]:
            raise ValueError("missing targeted review or edition")
    agents = (ROOT / "AGENTS.md").read_text()
    caller = (ROOT / ".github/workflows/sces-ci.yml").read_text()
    if not all(pin in agents for pin in (STANDARD, POLICY, BUNDLE)) or caller.count(POLICY) != 2:
        raise ValueError("inconsistent adoption pins")
    if "sces/** -text" not in (ROOT / ".gitattributes").read_text().splitlines():
        raise ValueError("missing evidence byte preservation")
    if (ROOT / "sces/publication.json").exists():
        raise ValueError("install and require the pinned production knowledge caller before selection")
    print("Adoption checks passed. No production qualification.")


if __name__ == "__main__":
    validate()

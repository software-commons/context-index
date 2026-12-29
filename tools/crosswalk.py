"""Validate declared directional relations without inferring semantic equivalence."""
from collections import Counter

MEANINGS = {"exact", "broader", "narrower", "partial", "disputed", "unknown"}


def check(rows):
    codes = {row["data"]["key"]: row["data"] for row in rows.values()
             if row["kind"] in {"occupation", "industry"}}
    incoming = Counter(target for data in codes.values() for target in data["successors"])
    for key, data in codes.items():
        targets = data["successors"]
        links = data["links"]
        if len(set(targets)) != len(targets) or len(links) != len(targets):
            raise ValueError("Repeated or missing link")
        state = data.get("mapping", "reported" if targets else "unknown")
        if state not in {"reported", "disputed", "unmapped", "unknown"} or bool(targets) != (state == "reported"):
            raise ValueError("Do not traverse unconfirmed or unmapped relations")
        for target, link in zip(targets, links):
            other = codes[target]
            if (data["scheme"] != other["scheme"] or data["owner"] != other["owner"]
                    or int(data["edition"]) >= int(other["edition"]) or other["code"] != link["code"]):
                raise ValueError("Invalid direction or target")
            if link["split"] is not (len(targets) > 1) or link["merged"] is not (incoming[target] > 1):
                raise ValueError("Incorrect cardinality")
            meaning = link.get("meaning", "unknown")
            if meaning not in MEANINGS or meaning == "disputed":
                raise ValueError("Withhold disputed links from the active graph")
            if meaning == "exact" and (link["split"] or link["merged"]):
                raise ValueError("Ambiguous reassignment")
    return sum(incoming.values())

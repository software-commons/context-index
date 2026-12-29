# Applicability audit · third candidate

The evidence and rich schema remain at 1.0.0. The projection schema and rules are 1.1.0. The new condition tables are interpretation inputs, checked against exact claims, inventoried in the ledger and reviewed with the product. Retain the first candidate at Git revision 26641f2ff43fe06e61caebd76c37579cd1c7be25 for historical comparison only. Never reuse its decisions.

## Operation brief

The audit covers all 196 admissions. Does an explicitly supplied property meet a documented condition or match a described observation? Scope is one dimension or named clause. A matched description cannot establish eligibility. No universal score, diagnosis, personal ability inference or present legal determination is supported. Six rules supplement the original 18 using the same interpreter.

| Rule | Inputs after id | Result |
| --- | --- | --- |
| attribute | term, present (boolean) | Explicit property agrees with or contradicts its expected polarity. Unsupported terms stay unresolved. |
| measure | term, amount (integer), unit | Compare inclusive bounds. Open high has no upper limit. Unsupported units, negative amounts and disputed equality are unresolved. |
| clause | term, left, right | Combine two components in declared order. Inputs are matched, contradicted or unresolved. Use checklist to bind actual evidence to both inputs. |
| code | owner, scheme, edition, code | Exact strings within the declared vocabulary. Wrong owner, scheme or edition and unrecognized codes are unresolved. |
| field-code | edition, field, value | Compare a string within its field. STATE 06 and STUSAB CA are separate. Summary levels are series specific. Preserve leading zeroes. |
| profile-item | item | Ask for task/ID or IM/element or LV/element. True means available for description. False means flagged for suppression or irrelevance. Unreported items remain unknown. |

Inspect registry/conditions/xx/ID.json or the lookup fact plan as canonical JSON. Read yes and no as properties expected present or absent. Omit unknowns. Use 230 for 2.30 cm in hundredth-cm, 3501 for 35.01 in hundredth-wpm, 500 for five percent in basis-points. Never round across an endpoint. Withhold inexact or incompatible quantities. Civil dates use YYYYMMDD within 2000–2030, covering all selected legal milestones. The reader returns unresolved for impossible or out-of-window days. The legacy client rejects malformed dates. Original effect, revised delayed effect, compliance and conditional correction are separate terms. The original effective operation retains its narrow delayed-date scope.

The observed list and study apparatus rows describe samples, procedures or devices. Mismatches concern that description only. Read manual and the rich frame, scope, conditions and limitations. Recruitment channels, sample sizes and observed statistics cannot establish universal entry requirements. Participant overlap stays unknown without evidence. Disputed criteria, vague health or ability wording and unrecovered trial rules require individual review. Never infer an arm, gender, disability or competence from another property.

## Offline examples

Run from the checkout or extracted kit with the reader installed.

```python
import sys
sys.path.insert(0, "tools")
from commons_engine import Engine
from client import checklist, conditions

reader = Engine.open("knowledge")
partial = conditions(reader, "study-0", {"exclusions": {"injury": True}})
assert partial["exclusions"]["condition"] == "contradicted"
assert partial["exclusions"]["missing"]
hand = checklist(reader, "protocol-8-cohort", {
    "pip-breadth": {"amount": 230, "unit": "hundredth-cm"}
})
assert hand["results"]["large"]["condition"] == "matched"
flags = checklist(reader, "protocol-47-cohort", {"prior-eye-tracker": True})
assert flags["results"]["naive"]["condition"] == "contradicted"
assert flags["results"]["naive"]["role"] == "description"
```

To compare the separate ability screen, pass {"natural-elite-or-similar-touch": {"amount": 40, "unit": "wpm"}} as the study-0 checklist input. It cannot resolve the configuration-a-net-10min practice score. An answer to one test supplies no answer to the other.

Use protocol traversal to evaluate the paired setting separately. Missing device evidence does not disable a separately documented screen. The legacy conditions interface supplies missing cohort dimensions explicitly. Use checklist for all named facts, including separate injury sites. Use either the combined report or individual sites. Never silently merge inconsistent testimony. The site-screen clause tests the site route. The exclusions clause tests the combined report. A decisive result can coexist with missing fields. Retain that gap and any unresolved reader status. Direct engine calls require all typed arguments. Partial reports go through checklist or conditions.

## Family boundaries

* The 22 cohorts have 22 separate apparatus plans. Arm selection, experience and measured performance are distinct. Protocol 6 conflicting equality remains unresolved unless another hand measure suffices. Protocol 13 leaves ambiguous clinical tests manual. Protocol 32 separates positive frequency from the lower exclusion and preserves ambiguous language wording. Study 2 couples laboratory and field devices with their respective prediction settings.
* For the 19 geography, time and federal records, use series-specific terms. ACS home use and actual workplace require independent inputs. Federal scope requires explicit agency and activity checks and review of the applicable exceptions. Select the function or component before testing triggers. Examine qualifying alternatives separately. A non-triggered route supplies no compliance verdict. Evaluate personal-device exceptions before control requirements. Assess layout only where individual alphabetic keys exist.
* The employer frame has its own plan. Models use establishment counts. The 35 historical bands use enterprise employment in the pay period including March 12, 2017. Their basis denotes this exact definition. Never backdate the later glossary. Use size, bands and overlap. Distinct-user aggregation is unsupported.
* For 59 classification endpoints use code, lookup, search and directed traversal. Links cannot automatically reassign people. For 38 profiles inspect task dates, response counts, analyst scales and precision alongside profile-item. Descriptive ratings cannot establish personal requirements. Roles, business functions, locale and work sites remain caller inputs where no classification exists.

## Extension

Add an identity, admission, immutable research, targeted independent decision and coverage snapshot. For a new population or scope record add a condition file sharded by the same ID. Pin the exact claim digest and follow schemas/domain/conditions.json. Pair points to a protocol by stable key. Classification and profile rows use their typed fields directly. No global list of study IDs or executable callback is needed. Add independent examples and rerun all gates. Never place code in a condition file. Reject stale bindings and invalidate previous trust after changes. Search and traversal return candidates. Inspect traces and current authorization before using any result.

## Reading a comparison in RC3

A caller can inspect an answer without parsing prose. The field names below refer to one entry in checklist results.

| Field | Interpretation |
| --- | --- |
| expected | Boolean polarity, inclusive integer bounds with unit and disputed points, or a logical operator and two ordered term names. An option in an any group can fail while the group matches. |
| supplied | The caller's exact Boolean or amount and unit. Null means no direct answer, including for derived groups. Never treat a supplied answer as source evidence. |
| condition | matched, contradicted or unresolved for this comparison only. |
| role | condition identifies a comparison criterion. description identifies a documented characteristic or procedure. Neither field establishes recruitment, personal ability or an actual observation of the caller. |
| components | Child verdicts for a group. Follow each child name in results for original inputs and evidence. |
| missing | Unanswered inputs, including any still missing after a decisive result. |
| evidence and claim_sha256 | Reader trace and exact plan claim. Follow each source ID in the candidate ledger. Operation and input hashes apply to executed comparisons. Missing inputs retain lookup evidence. |
| status and reason | Preserve reader qualification separately from the verdict. Prose labels the comparison target and caller response. |

The general conditions interface preserves the supplied argument object, including omissions. For exclusions, operands binds injury and difficulty to their individual explanations. A direct clause combines statuses supplied by the caller. Use checklist for evidence-backed evaluation of both children. An unsupported dimension has null expected and role unsupported. A wrong unit or disputed point leaves the target visible but the comparison unresolved. Unsupported checklist names and contradictory aggregate reports raise errors.

```python
general = conditions(reader, "protocol-18-cohort", {"speed": {"speed": 45}})["speed"]
assert general["condition"] == "unresolved"
plan = general["checklist"]
assert plan["touch-ability"]["expected"]["unit"] == "wpm"
assert plan["performance"]["expected"]["terms"] == ["touch-ability", "errors"]
answers = checklist(reader, "protocol-18-cohort", {
    "touch-typist": False, "past-upper-extremity-disorder": True,
    "touch-ability": {"amount": 45, "unit": "wpm"},
    "errors": {"amount": 500, "unit": "basis-points"}
})["results"]
assert answers["touch-typist"]["expected"] is True
assert answers["touch-typist"]["supplied"] is False
assert answers["performance"]["condition"] == "matched"
```

The checklist returned for unsupported legacy screens is a catalog of this record's supported terms. The caller chooses the intended comparison and supplies fresh inputs. Nothing maps speed to ability automatically. Protocol 18 describes 45 WPM and protocol 19 describes 40 WPM, each with at most 500 basis points of errors. These reported sample criteria do not establish the recruitment process. Look up the separate protocol for the apparatus and the cohort for its sampling frame. Shared notes carry manual_evidence for both records and are withheld if either loses support.

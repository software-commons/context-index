# Context Index 1.0.0 candidate

**On hold for protocol 75.** Use this edition for historical comparison only.
See the [affected records and replacement steps](../research/protocol-75-review.md).
The review checker rejects this selection and both affected claim revisions
even when the archive and external record digests match. Earlier offline
copies predate this hold. The instructions below describe the historical
build and the checks required for a replacement. No publication authorization accompanies these files. A true predicate is only a scoped result. Preserve unresolved conditions and the approval state returned by the interpreter.

## Third candidate · explainable client

This package supersedes both prior candidates for evaluation. It retains the RC2 knowledge, cases, interpreter and frozen evidence. The client, comparison receipts, tests and audit register changed. Historical decisions do not resolve the current hold. Neither earlier decision applies. No tag, release or current authority accompanies RC3.

| Historical package | Protected main | Archive SHA-256 |
| --- | --- | --- |
| RC1 | 26641f2ff43fe06e61caebd76c37579cd1c7be25 | 5749c62021c2333e0604035129bde7721dd708146358ecea5590a19d2d0c52f5 |
| RC2 | c0cf10b88934ce7ae521cc0b6ff15c16bce94ee9 | 60e322889c2a44ea3e014a987029dddca0e3b0b77d882a53ce429c5f5bb4a7fe |

Keep each historical archive, ledger and external decisions together. For the current client, inspect comparison and discovery in the demonstration output. Run tests/test_explanations.py via unittest discovery with the reviewed reader installed. See the [audit register](../research/functional-audit.md) for the scientific disposition and comparison paths.

## RC2 changes from the first candidate

The evidence remains unchanged. This candidate introduces projection schema and rules 1.1.0. Retain the first archive for historical replay only. Obtain new external decisions. A sufficient exclusion is decisive even with another answer missing. The client exposes both successor candidates.

## Read without code

Read registry/coverage/current.json and research/closure.md for denominators. Inspect knowledge/context.json for complete records and knowledge/knowledge.json for the declarative projection and evidence ledger. The [register](interpretation.md) and [applicability supplement](applicability.md) define all 24 operations, units, controlled terms, exclusions and roles. knowledge/cases.json has 176 reference requests. Follow each ID through qualification/candidate.json to its exact claim, source and review paths. The same file lists input, operation, result and artifact hashes. Its own digest and the offline archive digest belong in external custody. The SCES selection binds the pre-selection Git commit. SCES claims and qualification reports live under sces/releases/context-v1-0-0/.

## Offline replay

Verify the entire archive digest against the independent delivery record before extraction. Work from the extracted root. The included wheel is a separate Apache-2.0 reader built from the pinned commit, with its own license and notices. It requires Python 3.11 or newer and no runtime dependencies. CI uses 3.12. The local reference replay uses 3.13. In a clean virtual environment run the following commands with that environment's Python.

```sh
python -I -B verify_kit.py
python -I -m pip install --no-index --no-deps --find-links reader software-commons-engine==1.1.1
python -I -B tools/client.py knowledge
python -I -B replay_cases.py
```

The first command checks file integrity only. The examples return evidence, reasons and pre-approval status. A blank condition cannot prove exclusion. For the same old developer profile retain both successor candidates. The unchanged actuary code still belongs to a different edition. Keep a separate business function, organization address, work location, language, locale and population in the caller. The example's choices are illustrative.

## Reproduce historical qualification in a full Git checkout

Use the exact policy, standard and reader commits in AGENTS.md and docs/governance.md. Keep the policy Git checkout at ../baseline, the organization standard at ../standard and the engine source at ../reader. Use Python 3.12 with the pinned SCES requirements, setuptools 80.9.0, wheel 0.45.1 and the reader installed with no build isolation. Run these commands at the repository root with clean output directories outside the checkout. Git history is required for the full SCES check. The offline archive does not replace it.

```sh
python -B tools/validate.py
python -B tools/registry.py ../baseline
python -B -m unittest discover -s tests
python -I -B ../baseline/tools/sces/validate.py --repo . --repository software-commons/context-index
python -B tools/product.py ../first
python -B tools/product.py ../second
git diff --no-index --exit-code ../first ../second
git diff --no-index --exit-code ../first knowledge
python -B tools/audit_product.py
python -I -B ../standard/tools/qualification/knowledge.py knowledge/knowledge.json knowledge/cases.json --index . --report-sha256 REPORT_PIN
```

Use the report pin from the reviewed knowledge caller, verified independently. No fixture or local ledger can activate approval. Check all three required GitHub Actions jobs at the candidate and merged revision. Recheck original evidence before 2027-06-28T00:00:00Z or immediately on any revalidation trigger. Do not reuse qualification after a pin, source, scope, dependency, validity, code or decision change.

## Correction, withdrawal and replay

For example, a correction to the test keyboard affects study-1, its paired study-0 device and setting, protocol traversal, lookup, search and any client using the resulting cohort. Use the bindings, link evidence and operation receipts to enumerate cases, then conservatively invalidate the whole signed product and notify downstream users. Retain old bytes. Disable current trust externally first. Issue a SCES advisory bound to the exact affected claims and report, withdraw or replace the active selection in a protected change, revise the active caller and validation expectations together and retain all historical reports. Add corrected revisions and new independent reviews before issuing a linked successor. Preserve previous IDs and aliases, and record splits and mergers directionally.

A host must obtain an authenticated current allowlist separately. Verify status, scope, exact revision, policy, report, artifact inventory, evidence, approval digest, reader, effective time, expiry and revocations before supplying an Approval. Never derive trust from this archive. A replay time can establish a historical answer only. tests/test_trust.py exercises isolated expired, altered, withdrawn and corrected fixtures. tests/test_product.py checks real evidence withdrawal. No production approval is simulated or embedded.

## Provenance

The frozen evidence source is a3b10a38aea102d0794d2490d2ea49ab9b7b123d. Technical execution 01a2c058-f6d0-7dd2-964a-ee5f50d98449 reviewed the identical tree at 79ac33c3f2cb8cbeabb9a49f6167237b0beff92e and reproduced 196 admissions and 19 tests. Scientific execution 01a2c059-0d45-7603-8388-93274d17f4a6 independently reconstructed the original 84 reference outcomes and checked original evidence for key thresholds. The 196 individual decision paths remain authoritative for record-level scope. These source reviews precede output review.

Original code is Apache-2.0. Original data and documentation are CC BY 4.0. See LICENSE, LICENSES, NOTICE and the individual source records for upstream terms. The 20 supplemental studies contribute structured methods facts and citations only. Follow publisher attribution and third-party restrictions for original material. No licensed article text or participant-level data is supplied as an attachment.

## Verify independent records

The delivery note identifies the decision digests received from separate reviewer executions. From the checkout run python -B tools/decision.py KIT SCIENTIFIC_JSON SCIENTIFIC_PIN TECHNICAL_JSON TECHNICAL_PIN using pins received independently of the dataset. This checks each review digest, its role and execution ID, the pass decision and unpublished state, source, policy, ledger and archive digests, completion time and the ledger's recheck deadline. Independently verify the full review scope and limitations, validity, reader, archive inventory, current authorization and revocations. The command cannot authenticate a digest or activate publication. Keep the decision files outside the package.

Use distinct scientific and technical execution IDs. Enter each as a nonblank string without control characters or surrounding whitespace. Alternative spellings of a UUID identify one execution. Do not use a nil UUID or malformed UUID URN. Other IDs are compared exactly, including case. Authenticate the underlying executions and their independence separately. Different labels alone cannot establish independent review. Use a completion time with a time zone accepted by Python datetime.fromisoformat. Use unique JSON keys throughout each record. Both reviewers must name the same archive and the same candidate ledger. The verifier compares the embedded ledger and every artifact it lists, including [attribution](../ATTRIBUTION.md), with this checkout. A matching archive digest and a matching checkout digest alone cannot establish that they belong together.

Keep the previous kit, ledger and decisions together for replay under their original controls. This ledger adds the attribution file and covers the revised verifier, tests and instructions. Obtain fresh decisions after correcting and replacing the selection. The separate archive inventory, evidence checks, reader verification and current authorization checks still apply.

## Archive rebuild

With a clean checkout, use python -B tools/kit.py ../standard ../baseline WHEEL OUTPUT.zip with the reviewed reader wheel. The builder compares the seven reader modules, LICENSE and NOTICE against the pinned Git file digests. It checks generated metadata from setuptools 80.9.0 and wheel 0.45.1 with LF or CRLF endings and reconciles the wheel RECORD against the original bytes. ZIP timestamps and compression can differ across builds. The supplied wheel is included byte for byte. File agreement alone cannot establish who built it. Compare the inventory and external archive digest. For exact ZIP bytes reuse that wheel and the same compression environment. The root copies of the two replay scripts are for extracted kits. The build identifier is the Git tree, which remains unchanged through a protected merge that preserves all bytes.

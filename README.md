# Context Index

Context Index is intended to describe who does the work and where evidence applies. It will make this knowledge independently usable by software researchers and practitioners, with the distinctions needed to interpret and compare it.

## Development status

Development includes a [synthetic offline implementation](docs/fixtures.md) and [research plan](research/brief.md). No qualified dataset, license grant or publication is available. Ruleset 30766626 requires a reviewed PR, strict GitHub Actions evidence and domain checks, and prevents deletion and force pushes to main. Protected adoption and independent approval remain necessary before research.

### Data layout and maintenance

Reserve registry/candidates/ for stable candidate IDs and dispositions. Each registry/entities/xx/ID.json holds one opaque lowercase 32-hex-digit identity, where xx is the first two digits. Allocate independently of names and codes. See schemas/domain/entity.json for the fixture profile. Require a label, kind, owner, scheme, edition, code, active state, aliases, directional mapping and evidence binding. Canonical admission additionally requires qualified field and relationship revisions, rights and independent review. Preserve prior labels as aliases, allocate new identities for splits or merges, retain retired IDs and derive reverse links from forward edges. Never overwrite historical releases.

Keep dated snapshots and current.json under registry/coverage/. Record methods in research/, evidence under sces/ and release selections separately from discovery. Generated views and offline packages are derived from frozen records. Add a compatible row or rule by issuing new immutable editions and replaying prior and new cases. Tests use isolated temporary directories. No synthetic inputs belong in the canonical registry.

## Purpose

Describe who does the work and where evidence applies. This domain merits independent stewardship because its identities, evidence, revisions, and maintenance cadence differ from those of its neighbors. A completed index should let a reader identify the relevant subject, distinguish its variants and conditions, trace its evidence, and understand where the answer is unknown. Software Commons can reuse that reference across domains; engineers can use it to make decisions without conflating different meanings or contexts.

## Information coverage

The intended inventory includes: Roles, occupations, skills, industries, business functions, geography, organization size bands, operating models, cohorts, classification editions and crosswalks. Include sourced applicability conditions for accessibility and jurisdiction. Records should preserve stable identities and aliases, applicable classifications and relationships, source editions, version or time boundaries, historical changes, and conditions that affect interpretation. Where quantities or results are relevant, record their units, method, context and uncertainty rather than treating a bare value as universal. Expected evidence includes versioned classification publishers, occupational surveys, scope documents and official applicability sources.

## Examples

These are illustrative modeling examples, not qualified research findings:

- A classification revision that splits one occupation into two retains an ambiguous crosswalk until evidence resolves it.
- Two overlapping professional populations cannot be added to estimate distinct users without accounting for overlap.

## Scope and ownership boundaries

Reference external classifications at exact editions. Keep customer details, budget limits and local policies in private scenarios. No worldwide legal or business directory. References to entities governed elsewhere should identify the owner and immutable release or revision; they do not transfer authority. Distinguish an external source citation from a cross-index data dependency.

## Dependencies

Required inputs apply to the named cross-index output at the proposed scope, not to all independent research. Conditional inputs become necessary for the specific assertion or question that activates them. An external source can be consulted without requiring a Commons release.

### Required upstream data

None.

### Conditional upstream data

None.

### Independent external evidence

Versioned classification publishers, occupational surveys, scope documents and official applicability sources.

### Direct downstream consumers

- [workflow-index](https://github.com/software-commons/workflow-index) — role and sector bindings.
- [workload-index](https://github.com/software-commons/workload-index) — population and organization context.
- [observation-index](https://github.com/software-commons/observation-index) — cohort and geographic scope.
- [software-atlas](https://github.com/software-commons/software-atlas) — population and applicability.

## Evidence and methodology

Future work should identify authoritative primary sources for each kind of claim, inspect exact editions and relevant passages, and record provenance, scope, conditions and reuse restrictions. Claims need stable identities and revisions, explicit evidence and independent verification; preserve conflicting evidence and distinguish unknown, untested and inapplicable from negative results. Explain discovery methods, coverage, exclusions and remaining gaps without implying completeness. Publish reproducible versioned outputs with immutable references and qualification evidence only when applicable gates have been satisfied.

The [index policy](https://github.com/software-commons/.github/blob/main/docs/INDEX_POLICY.md), [index repository standard](https://github.com/software-commons/.github/blob/main/docs/standards/INDEX_REPOSITORY_STANDARD.md), and [evidence standard](https://github.com/software-commons/.github/blob/main/docs/standards/EVIDENCE_STANDARD.md) govern future work. SCES adoption is required before substantive research. This charter does not claim those controls have already been implemented or passed.

## Relationship to Software Atlas

[Software Atlas](https://github.com/software-commons/software-atlas) is intended to use independently versioned knowledge to compare existing alternatives and evaluate opportunities for improvement. For example, a classification revision that splits one occupation into two retains an ambiguous crosswalk until evidence resolves it. Atlas would combine the applicable evidence with a user's requirements and scenario, retaining uncertainty rather than treating this example as a finding.

## Related repositories

- [workflow-index](https://github.com/software-commons/workflow-index) — Represent how work gets done and which combinations of abilities can achieve it.
- [workload-index](https://github.com/software-commons/workload-index) — Specify how much work, of what mix, must be handled under which conditions.
- [observation-index](https://github.com/software-commons/observation-index) — Preserve comparable observations about demand, supply and actual outcomes over time.
- [software-atlas](https://github.com/software-commons/software-atlas) — Help managers choose an intervention and developers judge the incremental value of a proposed project.
- [Software Commons governance](https://github.com/software-commons/.github) — shared mission, policies and standards.
